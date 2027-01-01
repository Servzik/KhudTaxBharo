"""What reviewers lost points on: wrong or lost figures, silent changes, and mistakes nobody mentions."""
import json
import re
import shutil
import subprocess
import threading
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.rules import load_pack
from engine.amounts import AmountError, parse_amount
from engine.compute import compute
from engine.guided import GuidedUpdate, apply
from engine.models import Entry, Evidence, ReturnData
from engine.planner import plan

ROOT = Path(__file__).resolve().parents[1]
PACK = load_pack('ay2026-27')
TODAY = date(2026, 7, 10)


def person(amounts, sources=(), **profile):
    d = ReturnData(entries=[Entry(category=k, amount=D(v), evidence=Evidence(confirmed=True)) for k, v in amounts.items()])
    d.profile = d.profile.model_copy(update={'residency': 'ROR', 'residency_confirmed': True, 'filing_date': TODAY, 'return_kind': 'original', **profile})
    d.guide.sources = list(sources); d.guide.started = True
    return d


def step(d, name, values=None, answers=None, **kw):
    return apply(GuidedUpdate(data=d, step=name, values=values or {}, answers=answers or {}, **kw))


def todo(d):
    return compute(d, PACK, TODAY)['actions']


# ---- typing less
@pytest.mark.parametrize('typed,value', [('1,05,000 + 2,800', '107800'), ('12,000 x 12', '144000'), ('12000*12', '144000'), ('₹12,000 × 12 + 500', '144500'),
                                         ('1.2 lakh + 50k', '170000'), ('+5000', '5000'), ('5000/- + 200', '5200')])
def test_small_sums_can_be_typed(typed, value):
    assert parse_amount(typed) == D(value)


@pytest.mark.parametrize('typed', ['5000 +', '+', '12000 x', 'x 12', '12000 x 12 x 2', '100 + abc', '10 / 2'])
def test_a_half_typed_sum_is_refused(typed):
    with pytest.raises(AmountError):
        parse_amount(typed)


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
def test_the_screen_reads_amounts_exactly_like_the_server():
    source = (ROOT / 'ui/guided.js').read_text(encoding='utf-8')
    code = source[source.index('function uiAmount(raw)'):source.index('function amountWords(raw)')]
    typed = ['5,00,000', '5 lakh', '1.2 cr', '-2,000', '(2,000)', '1,05,000 + 2,800', '12,000 x 12', '₹12,000 × 12 + 500', '5000 +', 'abc', '12000 x 12 x 2', '-5000 + 2000', '50k', '5000/- + 200', '100 + abc']
    out = json.loads(subprocess.run(['node', '-e', code + f';console.log(JSON.stringify({json.dumps(typed)}.map(uiAmount)))'], capture_output=True, text=True, encoding='utf-8', timeout=20, check=True).stdout)
    for text, shown in zip(typed, out):
        try: value = float(parse_amount(text, signed=True))
        except AmountError: value = None
        assert shown == value, text


# ---- impossible figures
def test_more_tax_deducted_than_the_income_could_bear_is_questioned():
    d = step(person({'salary': '1440000'}, ['salary']), 'payments', {'tds': '1600000'}, {'deducted': 'yes', 'collected': 'no', 'extra_payments': 'no'})
    assert [x for x in todo(d) if x.startswith('Check the tax deducted')]
    sure = step(d, 'payments', {'tds': '1600000'}, {'tds_sure': 'yes'})
    assert not [x for x in todo(sure) if x.startswith('Check the tax deducted')]
    changed = step(sure, 'payments', {'tds': '1700000'}, {})
    assert [x for x in todo(changed) if x.startswith('Check the tax deducted')]              # a new figure is asked about again
    usual = step(person({'salary': '9000000'}, ['salary']), 'payments', {'tds': '2900000'}, {'deducted': 'yes', 'collected': 'no', 'extra_payments': 'no'})
    assert not [x for x in todo(usual) if x.startswith('Check the tax deducted')]


# ---- final ticks
def ticked(amounts, sources):
    return step(person(amounts, sources), 'finish', answers={'income_complete': 'yes', 'reconciled': 'yes'})


def test_final_ticks_stay_unless_income_or_tax_paid_changes():
    d = ticked({'salary': '1500000'}, ['salary'])
    for name, values, answers in (('deductions', {'80c': '150000'}, {'hra_city': 'Pune', 'landlord': 'unrelated'}), ('salary', {'salary': '1500000'}, {'arrears': 'no'})):
        d = step(d, name, values, answers)
        assert d.profile.income_complete and d.profile.reconciliation_complete and 'finish' in d.guide.completed, name
    assert d.guide.recheck == ''


def test_when_the_ticks_clear_the_person_is_told_why():
    d = step(ticked({'salary': '1500000'}, ['salary']), 'salary', {'salary': '1600000'})
    assert not d.profile.income_complete and d.guide.recheck == 'salary'
    again = step(d, 'finish', answers={'income_complete': 'yes', 'reconciled': 'yes'})
    assert again.guide.recheck == ''


def test_each_missing_tick_is_its_own_to_do_and_is_not_listed_twice():
    d = step(person({'salary': '1500000'}, ['salary']), 'finish', answers={'income_complete': 'no', 'reconciled': 'no'})
    assert not [x for x in todo(d) if 'Final checks' in x and 'remaining questions' in x]
    assert len([x for x in todo(d) if x.startswith(('Confirm that all income', 'Finish reconciliation'))]) == 2


# ---- one figure for a freelancer's profit
def test_the_filing_step_and_the_copy_list_show_the_same_profit():
    d = person({'freelance_receipts': '2200000', 'fno_profit': '-60000', 'fno_turnover': '800000'}, ['freelance', 'trading'], business_mode='44ada', eligible_profession_confirmed=True)
    r = compute(d, PACK, TODAY); p = plan(d, r, PACK, TODAY)
    text = next(x for s in p['filing_steps'] if s['id'] == 'fill' for x in s['items'] if '44ADA row' in x)
    row = next(x for x in p['portal_values'] if x['item'] == 'Presumptive income (44ADA)')
    assert D(row['amount']) == 1100000 and '₹11,00,000' in text and '10,40,000' not in text
    assert [x for x in p['portal_values'] if x['item'].startswith('Year-end figures')]      # the portal asks for these, so the list says so


# ---- saving, locking, renaming, deleting
@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / 'private.vault'), base_url='http://127.0.0.1') as c:
        c.headers['X-ITR-Token'] = c.get('/api/session').json()['token']
        yield c


def test_working_without_saving_for_long_does_not_lock_the_moment_it_is_saved(client, monkeypatch):
    import api.app as app
    now = [app.time.monotonic()]
    monkeypatch.setattr(app.time, 'monotonic', lambda: now[0])
    now[0] += 3600                                                   # an hour of answering before the first save
    assert client.post('/api/unlock', json={'passphrase': 'synthetic passphrase only', 'create': True}).status_code == 200
    assert client.get('/api/session').json()['unlocked']
    now[0] += 800
    client.post('/api/preview', json={'profile': {'name': 'x'}})     # typing counts as activity
    now[0] += 800
    assert client.get('/api/session').json()['unlocked']
    now[0] += 901                                                    # only the 30-second check, which is not activity
    assert not client.get('/api/session').json()['unlocked']


def test_the_unlocked_answer_is_never_older_than_the_rest_of_the_reply(client, monkeypatch):
    import api.app as app
    started, release = threading.Event(), threading.Event()
    slow = app.load_pack
    def wait(period): started.set(); release.wait(5); return slow(period)
    monkeypatch.setattr(app, 'load_pack', wait)
    out = {}
    t = threading.Thread(target=lambda: out.update(client.get('/api/session').json())); t.start()
    assert started.wait(5)
    client.app.state.vault.create('synthetic passphrase only')       # saved while the reply is being put together
    release.set(); t.join(10)
    assert out['unlocked']


def test_a_return_can_be_deleted_only_by_name(client):
    client.post('/api/unlock', json={'passphrase': 'synthetic passphrase only', 'create': True})
    a, b = (client.post('/api/returns', json={'name': n}).json()['data']['profile']['id'] for n in ('Mine', 'Brother'))
    assert client.request('DELETE', '/api/returns/' + a, json={'name': 'Brother'}).status_code == 400
    assert client.request('DELETE', '/api/returns/' + a, json={'name': 'Mine'}).status_code == 200
    assert [x['id'] for x in client.get('/api/returns').json()] == [b]


def test_one_passphrase_opens_every_return_and_goes_with_the_last_one(client):
    phrase = {'passphrase': 'synthetic passphrase only'}
    client.post('/api/unlock', json={**phrase, 'create': True})
    a, b = (client.post('/api/returns', json={'name': n}).json()['data']['profile']['id'] for n in ('Mine', 'Brother'))
    client.post('/api/lock')
    assert client.post('/api/unlock', json=phrase).status_code == 200 and len(client.get('/api/returns').json()) == 2
    assert not client.request('DELETE', '/api/returns/' + a, json={'name': 'Mine'}).json()['last']
    session = client.get('/api/session').json()
    assert session['exists'] and session['unlocked']                     # the other return is still there, under the same passphrase
    assert client.request('DELETE', '/api/returns/' + b, json={'name': 'Brother'}).json()['last']
    session = client.get('/api/session').json()
    assert not session['exists'] and not session['unlocked']             # nothing is left to lock
    assert client.post('/api/unlock', json={'passphrase': 'another synthetic phrase', 'create': True}).status_code == 200


def test_coming_back_another_day_adds_no_work(client):
    client.post('/api/unlock', json={'passphrase': 'synthetic passphrase only', 'create': True})
    first = client.post('/api/returns', json={'name': 'Mine', 'filing_date': '2026-05-01', 'return_kind': 'original'}).json()
    rid, data = first['data']['profile']['id'], first['data']
    data['guide']['started'] = True
    client.put('/api/returns/' + rid, json={'data': data, 'revision': first['revision']})
    again = client.get('/api/returns/' + rid).json()
    assert again['data']['profile']['filing_date'] == date.today().isoformat()
    assert not [x for x in again['result']['actions'] if 'filing date' in x.lower() or 'original-return date' in x]
    data = again['data']; data['profile']['filing_date'] = '2026-05-01'; data['guide']['answers']['already_filed'] = 'yes'
    filed = client.put('/api/returns/' + rid, json={'data': data, 'revision': again['revision']}).json()
    assert filed['data']['profile']['filing_date'] == '2026-05-01'                          # a return already filed keeps its date


@pytest.mark.parametrize('sample', ['demo-salary', 'demo-simple'])
@pytest.mark.parametrize('today', [date(2026, 7, 1), date(2026, 12, 29), date(2027, 2, 1)])
def test_a_finished_example_has_nothing_left_to_do(sample, today):
    from api.demo import demo
    d = demo(sample, today)
    assert compute(d, load_pack(d.profile.period), today)['actions'] == []


# ---- second round
def test_crypto_and_trading_are_asked_apart():
    d = step(ReturnData(), 'sources', answers={'residency': 'ROR', 'age': 'under60'}, sources=['salary', 'crypto'])
    d = step(d, 'crypto', {'vda_profit': '25000'})
    assert 'crypto' in d.guide.completed and 'trading' not in d.guide.sources      # no intraday or F&O to answer for
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['salary', 'crypto', 'trading'])
    d = step(d, 'trading', {'fno_profit': '-60000', 'intraday_profit': '0', 'fno_turnover': '800000'})
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['salary', 'trading'])
    held = {e.category: e.amount for e in d.entries}
    assert 'vda_profit' not in held and held['fno_profit'] == D('-60000') and set(d.guide.parked) == {'crypto'}
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['salary', 'crypto', 'trading'])
    assert sum(e.amount for e in d.entries if e.category == 'vda_profit') == D('25000') and not d.guide.parked


def test_a_return_saved_before_the_split_keeps_its_answers():
    d = person({'vda_profit': '25000', 'intraday_profit': '0', 'fno_profit': '0'}, ['trading'])
    old = d.model_dump(mode='json'); old['guide'].update(sources=['trading'], completed=['sources', 'trading', 'payments', 'finish'])
    new = ReturnData.model_validate(old)
    assert new.guide.sources == ['crypto', 'trading'] and {'crypto', 'trading'} <= set(new.guide.completed)
    assert ReturnData.model_validate(new.model_dump(mode='json')) == new
    plain = person({'fno_profit': '5000', 'fno_turnover': '9000'}, ['trading'])
    assert ReturnData.model_validate(plain.model_dump(mode='json')).guide.sources == ['trading']


@pytest.mark.parametrize('extra,words', [({}, 'the HRA your employer paid you and your basic salary'), ({'hra_received': '100000'}, 'Add your basic salary'),
                                         ({'hra_received': '100000', 'hra_salary': '3000000'}, 'above 10% of your basic salary')])
def test_rent_that_does_not_count_says_why(extra, words):
    d = person({'salary': '4000000', 'rent_paid': '216000', **extra}, ['salary'], hra_same_period_confirmed=True, landlord_relationship='unrelated')
    r = compute(d, PACK, TODAY)
    assert words in plan(d, r, PACK, TODAY)['regimes']['rent_note']


def test_rent_that_counts_has_no_note():
    d = person({'salary': '1440000', 'rent_paid': '216000', 'hra_received': '240000', 'hra_salary': '720000'}, ['salary'], hra_same_period_confirmed=True, landlord_relationship='unrelated')
    assert plan(d, compute(d, PACK, TODAY), PACK, TODAY)['regimes']['rent_note'] == ''


@pytest.mark.parametrize('today,words', [(date(2026, 10, 1), 'pay by 21 October 2026'), (date(2026, 11, 5), 'ended on 21 October 2026')])
def test_a_notice_says_by_when(today, words):
    from engine.check import FiledReturn, review
    from parsers.filed_return import read as read_filed
    doc = read_filed('notice-sample.pdf', (ROOT / 'examples/notice-sample.pdf').read_bytes())
    d = person({'freelance_receipts': '2400000'}, ['freelance'], business_mode='44ada')
    out = review(d, compute(d, PACK, TODAY), PACK, FiledReturn.model_validate(doc), today, compare_app=False)
    said = ' '.join(out['next'])
    assert '21 September 2026' in said and words in said and 'If you do not agree' in said


def test_the_disputed_rule_names_one_amount():
    d = person({'freelance_receipts': '2200000', 'stcg_111a': '40000', 'ltcg_112a': '160000'}, ['freelance', 'india'], business_mode='44ada', eligible_profession_confirmed=True)
    note = plan(d, compute(d, PACK, TODAY), PACK, TODAY)['rebate_note']
    assert re.fullmatch(r'₹[\d,]+', note['more']) and note['more'] in note['title']
    assert '${esc(n.more)}' in (ROOT / 'ui/guided.js').read_text(encoding='utf-8')      # already written as money


def test_the_payment_step_never_asks_for_a_minus_amount():
    late = date(2026, 12, 28)
    d = person({'salary': '1500000', 'savings_interest': '6500', 'deposit_interest': '28000', 'tds': '107800'}, ['salary', 'interest'], filing_date=late, return_kind='belated')
    r = compute(d, PACK, late)
    pay = next(s for s in plan(d, r, PACK, late)['filing_steps'] if s['id'] == 'pay')['items']
    assert 'tax ₹0, interest ₹0, fee ₹80.' in pay[0] and '-' not in pay[0].replace('e-', '')
    assert 'still file by 31 Dec 2026' in pay[-1]
    d.entries[-1].amount = D('50000')      # with more tax than TDS, each part is named in full
    r = compute(d, PACK, late); n = r['regimes']['new']
    pay = next(s for s in plan(d, r, PACK, late)['filing_steps'] if s['id'] == 'pay')['items'][0]
    parts = [D(x.replace(',', '')) for x in re.findall(r'(?:tax|interest|fee) ₹([\d,]+)', pay.split('On the payment form:')[1])]
    assert sum(parts) == n['estimated_balance'] and parts[2] == n['fees'] and abs(parts[1] - n['interest']) <= 1


# ---- third round
def test_income_ticked_again_needs_no_second_round():
    d = step(ReturnData(), 'sources', answers={'residency': 'ROR', 'age': 'under60'}, sources=['interest', 'crypto'])
    d = step(d, 'interest', {'savings_interest': '4000', 'deposit_interest': '0'})
    d = step(d, 'crypto', {'vda_profit': '25000'})
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['interest'])
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['interest', 'crypto'])
    assert {'interest', 'crypto'} <= set(d.guide.completed) and not d.guide.parked
    d = step(d, 'sources', answers={'residency': 'ROR'}, sources=['interest', 'crypto', 'salary'])
    assert 'salary' not in d.guide.completed                                                 # a new kind of income is still asked


@pytest.mark.parametrize('extra', [{}, {'hra_salary': '900000'}])
def test_the_nps_idea_stays_inside_its_limit(extra):
    d = person({'salary': '1800000', **extra}, ['salary'])
    idea = next(i for i in plan(d, compute(d, PACK, TODAY), PACK, TODAY)['savings'] if 'into NPS' in i['title'])
    paid = D(re.search(r'pay ₹([\d,]+)', idea['title'])[1].replace(',', ''))
    assert paid == D('126000') and 0 < idea['saving'] < paid                                # 14% of a basic pay of 9 lakh; tax saved is less than money put in


def test_gains_without_a_loss_do_not_talk_about_losses():
    def note(**v):
        d = person(v, ['india'])
        rows = plan(d, compute(d, PACK, TODAY), PACK, TODAY)['statement']
        return next(x['note'] for x in reversed(rows) if x['head'] == 'gains')
    assert note(stcg_111a='40000', ltcg_112a='160000') == ''
    assert 'Losses are set off' in note(stcg_111a='-40000', ltcg_112a='160000')


# ---- last round
def test_a_late_notice_says_what_it_costs_today():
    from engine.check import FiledReturn, review
    from parsers.filed_return import read as read_filed
    doc = FiledReturn.model_validate(read_filed('notice-sample.pdf', (ROOT / 'examples/notice-sample.pdf').read_bytes()))
    d = person({'freelance_receipts': '2400000'}, ['freelance'], business_mode='44ada')
    said = lambda day: ' '.join(review(d, compute(d, PACK, TODAY), PACK, doc, day, compare_app=False)['next'])
    assert 'about ₹8,080 today' in said(date(2026, 10, 22))        # 8,000 due by 21 October: one day late counts as a month
    assert 'about ₹8,080 today' in said(date(2026, 11, 21)) and 'about ₹8,160 today' in said(date(2026, 11, 22))
    assert 'about ₹8,240 today' in said(date(2026, 12, 28))
    assert 'today' not in said(date(2026, 10, 21))


def test_tax_deducted_is_looked_up_on_form_16_first():
    from engine.guided import describe
    assert [e['platform'] for e in describe(ReturnData())['where']['tds']['entries']][:2] == ['form16', 'bank']


def test_the_disputed_rule_says_what_it_would_do_to_the_refund():
    d = person({'freelance_receipts': '2200000', 'stcg_111a': '40000', 'ltcg_112a': '160000', 'tds': '220000'}, ['freelance', 'india'], business_mode='44ada', eligible_profession_confirmed=True)
    r = compute(d, PACK, TODAY); note = plan(d, r, PACK, TODAY)['rebate_note']
    n, more = r['regimes']['new'], D(note['more'].replace('₹', '').replace(',', ''))
    shown = [D(x.replace(',', '')) for x in re.findall(r'₹([\d,]+)', note['after'])]
    assert shown == [-(n['estimated_balance'] + r['regimes']['new']['rebate_risk']['more']), -n['estimated_balance']] and shown[1] - shown[0] == more


def test_locking_leaves_nothing_in_the_page():
    source = (ROOT / 'ui/guided.js').read_text(encoding='utf-8')
    forget = re.search(r'function forgetReturn\(\)\{(.*?)\}\n', source)[1]
    assert all(f'state.{k}=' in forget for k in ('returns', 'lastImport', 'undo', 'seen', 'check'))
    for place in re.findall(r'state\.session\.unlocked=false;(.{0,60})', source + (ROOT / 'ui/app.js').read_text(encoding='utf-8')):
        assert 'forgetReturn()' in place or "profile.id!=='draft'" in place, place
