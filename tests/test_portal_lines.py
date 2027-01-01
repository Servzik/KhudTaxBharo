"""One line per sale where the portal wants it, one line for all where it does not, and the 31 March figures."""
import io
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from api.app import create_app
from api.rules import load_pack
from api.worksheet import export_xlsx
from engine.compute import compute
from engine.documents import apply_document
from engine.guided import GuidedUpdate, apply
from engine.models import Entry, Evidence, ReturnData, Sale, YearEnd
from engine.planner import plan
from engine.portal_lines import quarter
from parsers.broker_reports import combine, extract

EX = Path(__file__).resolve().parents[1] / 'examples'
PACK = load_pack('ay2026-27')
TODAY = date(2026, 7, 10)


def read(name):
    return extract(name, (EX / name).read_bytes())


def filled(*docs, **changed):
    """A return with every amount of these reports taken over, as the reader window does it."""
    d = ReturnData()
    d.profile = d.profile.model_copy(update={'residency': 'ROR', 'residency_confirmed': True, 'filing_date': TODAY, 'return_kind': 'original'})
    totals = {r['key']: str(r['total']) for r in combine(docs)}
    return apply_document(d, {**totals, **changed}, 'reports (reviewed)', None, [x for doc in docs for x in doc['sold']])


def planned(d):
    return plan(d, compute(d, PACK, TODAY), PACK, TODAY)


def bigger(d):
    """Some other gain, so that the form is ITR-2 and not the short one."""
    d.entries.append(Entry(category='foreign_stcg', amount=D(1000), evidence=Evidence(confirmed=True)))
    return d


def lines(p, word):
    """[{column: (shown, copied)}] of the row whose title has this word."""
    r = next(x for x in p['portal_values'] if word in x['item'] and x['table'])
    return [{c: (cell['show'], cell['copy']) for c, cell in zip(r['table']['columns'], row)} for row in r['table']['rows']]


def groww(short=(), long=()):
    """A Groww-style statement with these trades: (name, isin, quantity, bought, cost, sold, sale value, profit)."""
    wb = Workbook(); ws = wb.active
    ws.append(['Groww']); ws.append(['Capital Gains Statement for stocks from 01-04-2025 To 31-03-2026']); ws.append([])
    ws.append(['Realised P&L']); ws.append(['Intraday P&L', 0]); ws.append(['Short Term P&L', sum(t[7] for t in short)]); ws.append(['Long Term P&L', sum(t[7] for t in long)]); ws.append([])
    for title, trades in (('Short Term trades', short), ('Long Term trades', long)):
        ws.append([title]); ws.append(['Stock name', 'ISIN', 'Quantity', 'Buy date', 'Buy price', 'Buy value', 'Sell date', 'Sell price', 'Sell value', 'Realised P&L'])
        for name, isin, n, bought, cost, sold, sale, profit in trades:
            ws.append([name, isin, n, bought, cost / n, cost, sold, sale / n, sale, profit])
        ws.append([])
    out = io.BytesIO(); wb.save(out)
    return extract('groww.xlsx', out.getvalue())


# ---- shares
def test_later_shares_are_one_line_with_the_fixed_words():
    p = planned(filled(read('groww-sample.xlsx')))
    [line] = lines(p, 'after 31 January 2018')
    assert line['ISIN'][1] == 'INNOTREQUIRD' and line['Name'][1] == 'CONSOLIDATED' and line['Bought'][1] == ''
    assert (line['Sale value'][1], line['Cost'][1], line['Expenses'][1]) == ('9879', '15000', '0')
    assert not {'Number', 'Sale price each'} & set(line)                                      # rule 492: these stay empty
    [short] = lines(p, 'Short-term share sales')
    assert (short['Sale value'][1], short['Cost'][1]) == ('38250', '20000')
    gain = next(x for x in p['portal_values'] if x['item'] == 'Short-term gain on listed equity (111A)')
    assert gain['source'] == 'check' and gain['amount'] == D('18250')


OLD = ('OLD LTD', 'INE000F01010', 40, '10-05-2015', 4000, '05-08-2025', 50000, 38000)         # the broker used 12,000 as the value on 31 January 2018
NEW = ('NEW LTD', 'INE000G01010', 10, '10-05-2023', 7000, '20-12-2025', 9000, 2000)


def test_shares_bought_before_february_2018_get_a_line_each():
    d = bigger(filled(groww(long=[OLD, NEW])))
    p = planned(d)
    [one] = lines(p, 'up to 31 January 2018')
    assert (one['Name'][1], one['ISIN'][1], one['Number'][1]) == ('OLD LTD', 'INE000F01010', '40')
    assert D(one['Number'][1]) * D(one['Sale price each'][1]) == D(one['Sale value'][1]) == 50000        # rule 485
    assert one['Cost'][1] == '4000' and one['Value on 31 Jan 2018, each'][1] == '300'                    # 12,000 over 40 shares
    [rest] = lines(p, 'after 31 January 2018')
    assert (rest['Sale value'][1], rest['Cost'][1]) == ('9000', '7000')                                  # the old share is not in it
    # Rules 486, 487 and 490 give back the gain the tax was worked out from.
    cost = max(D(4000), min(D(50000), D(300) * 40))
    assert (50000 - cost) + (9000 - 7000) == D(compute(d, PACK, TODAY)['input_totals']['ltcg_112a'])


def test_an_old_share_without_its_2018_value_says_look_it_up():
    p = planned(bigger(filled(groww(long=[('OLD LTD', 'INE000F01010', 40, '10-05-2015', 4000, '05-08-2025', 50000, 46000)]))))
    assert lines(p, 'up to 31 January 2018')[0]['Value on 31 Jan 2018, each'] == ('Look up', '')
    assert any('31 January 2018' in x for x in p['gather'])
    assert not [x for x in p['portal_values'] if 'after 31 January 2018' in x['item']]                   # nothing was bought later


def test_a_cost_the_reader_does_not_understand_is_not_listed():
    doc = groww(short=[('ODD LTD', 'INE000H01010', 10, '10-05-2025', 5000, '20-12-2025', 9000, 1000)])
    assert doc['sold'] == [] and any('not simply sale value less cost' in w for w in doc['warnings'])


def test_several_reports_are_added_and_a_typed_share_sale_joins_in():
    d = filled(read('groww-sample.xlsx'), read('indmoney-sample.xlsx'))
    d.sales.append(Sale(asset='listed_equity', description='Typed', bought=date(2022, 1, 1), sold=date(2025, 7, 1), sale_value=D(5000), cost=D(3000), expenses=D(20)))
    [line] = lines(planned(d), 'after 31 January 2018')
    assert (line['Sale value'][1], line['Cost'][1], line['Expenses'][1]) == ('104879', '78000', '120')   # 9,879.25 + 90,000 + 5,000; 15,000 + 60,000 + 3,000; 100 + 20


def test_a_total_changed_by_hand_says_what_the_lines_leave_out():
    p = planned(filled(read('groww-sample.xlsx'), stcg_111a='30000'))
    row = next(x for x in p['portal_values'] if x['item'] == 'Short-term gain on listed equity (111A)')
    assert row['source'] == 'type' and '₹18,250 of this' in row['note'] and '₹11,750' in row['note']


def test_a_typed_total_alone_works_as_before():
    d = ReturnData(entries=[Entry(category=k, amount=D(v), evidence=Evidence(confirmed=True)) for k, v in {'ltcg_112a': '160000', 'vda_profit': '25000'}.items()])
    d.profile = d.profile.model_copy(update={'residency': 'ROR', 'residency_confirmed': True, 'filing_date': TODAY})
    p = planned(d); by = {x['item']: x for x in p['portal_values']}
    assert by['Long-term gain on listed equity (112A)']['amount'] == 160000 and 'one line' in by['Long-term gain on listed equity (112A)']['note']
    assert by['Crypto gains (115BBH, 30%)']['source'] == 'type'
    assert not [x for x in p['portal_values'] if x['table']]
    assert len([x for x in p['gather'] if 'broker' in x or 'exchange' in x]) == 2


# ---- crypto
def test_every_crypto_sale_has_its_line():
    p = planned(filled(read('coinswitch-sample.xlsx')))
    btc, eth = lines(p, '2 crypto sales')
    assert (btc['Bought'][1], btc['Sold'][1], btc['Cost'][1], btc['Sale value'][1]) == ('02/01/2025', '01/06/2025', '40000', '46000')
    assert btc['Income'] == ('₹6,000', '') and eth['Income'] == ('−₹2,000', '')                          # the portal works the income out
    total = next(x for x in p['portal_values'] if x['item'] == 'Crypto gains (115BBH, 30%)')
    assert total['source'] == 'check' and total['amount'] == 6000                                        # rule 503: only positive income is added


def test_set_aside_crypto_takes_its_sales_with_it():
    step = lambda d, sources: apply(GuidedUpdate(data=d, step='sources', answers={'residency': 'ROR'}, sources=sources))
    d = filled(read('coinswitch-sample.xlsx'), read('groww-sample.xlsx'))
    d = step(d, ['india', 'trading'])
    assert {x.key for x in d.sold} == {'stcg_111a', 'ltcg_112a'} and not [x for x in planned(d)['portal_values'] if 'crypto' in x['item'].lower()]
    d = step(d, ['india', 'trading', 'crypto'])
    assert {x.key for x in d.sold} == {'stcg_111a', 'ltcg_112a', 'vda_profit'} and len(lines(planned(d), '2 crypto sales')) == 2


def test_reading_a_report_again_does_not_double_its_sales():
    d = filled(read('coinswitch-sample.xlsx'))
    doc = read('coinswitch-sample.xlsx')
    again = apply_document(d, {'vda_profit': '6000'}, 'again', None, doc['sold'])
    assert len(again.sold) == 1 and len(again.sold[0].rows) == 2
    assert apply_document(d, {'vda_profit': '9000'}, 'another report without a list').sold == []         # the new total has no lines yet


# ---- when in the year
@pytest.mark.parametrize('day,part', [((2025, 4, 1), 0), ((2025, 6, 15), 0), ((2025, 6, 16), 1), ((2025, 9, 15), 1), ((2025, 9, 16), 2), ((2025, 12, 15), 2), ((2025, 12, 16), 3), ((2025, 12, 31), 3),
                                      ((2026, 1, 1), 3), ((2026, 3, 15), 3), ((2026, 3, 16), 4), ((2026, 3, 31), 4)])
def test_the_five_parts_of_the_year(day, part):
    assert quarter(date(*day)) == part


def test_gains_are_split_over_the_year_only_when_the_dates_are_known():
    p = planned(filled(read('groww-sample.xlsx'), read('coinswitch-sample.xlsx')))
    split = {x['item']: [c['copy'] for c in x['table']['rows'][0]] for x in p['portal_values'] if x['schedule'] == 'Schedule CG · table F' and x['table']}
    assert split == {'When you made the short-term share gains': ['0', '0', '18250', '0', '0'], 'When you made the crypto gains': ['6000', '0', '0', '0', '0']}
    p = planned(filled(read('groww-sample.xlsx'), stcg_111a='30000'))
    row = next(x for x in p['portal_values'] if x['item'] == 'When you made the short-term share gains')
    assert row['table'] is None and '15 June' in row['note']


# ---- 31 March
def pro(year_end=None, turnover=None, gains=False):
    amounts = {'freelance_receipts': '2200000'} if turnover is None else {'business_turnover': turnover}
    if gains: amounts['stcg_111a'] = '5000'
    d = ReturnData(entries=[Entry(category=k, amount=D(v), evidence=Evidence(confirmed=True)) for k, v in amounts.items()], year_end=year_end or YearEnd())
    d.profile = d.profile.model_copy(update={'residency': 'ROR', 'residency_confirmed': True, 'filing_date': TODAY, 'business_mode': '44ada' if turnover is None else 'none',
                                             'eligible_profession_confirmed': turnover is None, 'business_44ad_confirmed': turnover is not None})
    return d


def test_31_march_figures_are_optional_and_follow_the_form():
    before = compute(pro(gains=True), PACK, TODAY)
    row = next(x for x in planned(pro(gains=True))['portal_values'] if x['action'] == 'year-end')
    assert row['text'] == 'Not entered yet' and not [x for x in before['actions'] if '31 March' in x]
    d = pro(YearEnd(cash=D(25000), debtors=D(120000), creditors=D(0), bank=D(90000)), gains=True)
    after = compute(d, PACK, TODAY)
    assert after['form'] == 'ITR-3' and after['regimes'] == before['regimes']                            # they change no tax
    [line] = lines(planned(d), 'Year-end figures')
    assert [v[1] for v in line.values()] == ['120000', '0', '0', '25000'] and not any('bank' in c.lower() for c in line)
    [line] = lines(planned(pro(d.year_end)), 'Year-end figures')                                         # without gains this is an ITR-4, which has a bank line
    assert [v[1] for v in line.values()] == ['0', '0', '120000', '90000', '25000']


def test_a_shop_is_asked_for_its_stock_and_a_missing_figure_shows():
    d = pro(YearEnd(cash=D(5000)), turnover='900000')
    p = planned(d)
    assert set(p['year_end']) == {'creditors', 'stock', 'debtors', 'bank', 'cash'}
    assert lines(p, 'Year-end figures')[0]['Unsold stock (stock-in-trade)'] == ('Not entered', '')
    assert any('31 March' in x for x in p['gather'])
    assert 'stock' not in planned(pro())['year_end']


# ---- around it
def test_the_short_forms_have_two_boxes_and_the_file_starts_with_them():
    d = filled(groww(long=[OLD, NEW]))
    p = planned(d)
    assert compute(d, PACK, TODAY)['form'] == 'ITR-1 candidate'
    [line] = lines(p, 'Share sales, all together')
    assert {k: v[1] for k, v in line.items()} == {'Total sale value': '59000', 'Total cost': '19000'}    # the old share counts with its 2018 value, 12,000
    assert p['draft_file']['sale_value'] == '59000' and p['draft_file']['gain'] == 40000
    assert planned(filled(groww(long=[NEW]), ltcg_112a='9000'))['draft_file']['sale_value'] == ''         # a changed total is not explained by the report


def test_the_worksheet_lists_each_sale():
    d = filled(read('coinswitch-sample.xlsx')); r = compute(d, PACK, TODAY); r['plan'] = plan(d, r, PACK, TODAY)
    sheet = load_workbook(io.BytesIO(export_xlsx(d, r, 'new')))['Fill the portal']
    said = [str(c.value) for row in sheet.iter_rows() for c in row if c.value is not None]
    assert any('Bought: 2 Jan 2025' in x and 'Sale value: ₹46,000' in x for x in said) and any('Coin: ETH' in x for x in said)


def test_older_returns_open_and_new_ones_survive_saving(tmp_path):
    d = filled(read('coinswitch-sample.xlsx'), read('groww-sample.xlsx')); d.year_end = YearEnd(cash=D('25000.50'))
    assert ReturnData.model_validate_json(d.model_dump_json()) == d
    old = d.model_dump(mode='json'); del old['sold'], old['year_end']
    assert ReturnData.model_validate(old).sold == [] and ReturnData.model_validate(old).year_end.cash is None
    with TestClient(create_app(tmp_path / 'v.vault'), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-ITR-Token'] = c.get('/api/session').json()['token']
        doc = c.post('/api/documents/extract', content=(EX / 'coinswitch-sample.xlsx').read_bytes(), headers={'X-File-Name': 'coinswitch-sample.xlsx'})
        assert doc.status_code == 200
        body = {'data': ReturnData().model_dump(mode='json'), 'values': {'vda_profit': '6000.00'}, 'source': 'CoinSwitch', 'sold': doc.json()['sold']}
        out = c.post('/api/documents/apply', json=body)
        assert out.status_code == 200 and len(out.json()['data']['sold'][0]['rows']) == 2
