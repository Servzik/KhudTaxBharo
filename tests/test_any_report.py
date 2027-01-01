"""Any broker's file: the person says which column is which, and nothing is read wrongly in silence."""
import json
from decimal import Decimal as D

import pytest

from parsers.broker_reports import ReportFailure, extract
from parsers.columns import read, tables

HEAD = 'Some Broker Ltd,,,,,,,\nRealised report,,,,,,,\n\nScrip,ISIN,Qty,Purchase Dt,Purchase Amt,Sale Dt,Sale Amt,Net Gain\n'
ROWS = ('ALPHA,INE000A01001,10,10-01-2025,"10,000",10-08-2025,"12,000","2,000"\n'      # 7 months: short
        'BETA,INE000B01001,5,10-05-2023,"20,000",15-06-2025,"30,000","10,000"\n'       # over 12 months: long
        'GAMMA,INE000C01001,1,10-06-2024,"5,500",10-06-2025,"5,000",-500\n'            # exactly 12 months: still short
        'DELTA,INE000D01001,1,01-07-2025,"5,000",01-07-2025,"5,300",300\n')            # same day: intraday


def go(text, what='equity', period='ay2026-27', **change):
    body = text.encode()
    table = tables('x.csv', body)[0]
    return read('x.csv', body, {'table': table['id'], 'what': what, 'columns': {**table['guess'], **change}}, period)


def values(doc):
    return {f['key']: f['value'] for f in doc['fields']}


def test_an_unknown_report_can_be_matched_by_hand():
    with pytest.raises(ReportFailure) as e:
        extract('x.csv', (HEAD + ROWS).encode())
    assert e.value.code == 'unknown_report'
    t = tables('x.csv', (HEAD + ROWS).encode())[0]
    titles = {c['index']: c['title'] for c in t['columns']}
    assert {k: titles[v] for k, v in t['guess'].items()} == {'name': 'Scrip', 'isin': 'ISIN', 'quantity': 'Qty', 'bought': 'Purchase Dt', 'cost': 'Purchase Amt',
                                                             'sold': 'Sale Dt', 'sale_value': 'Sale Amt', 'gain': 'Net Gain'}
    assert t['rows'] == 4 and t['columns'][0]['samples'][:2] == ['ALPHA', 'BETA']


def test_shares_are_split_by_how_long_they_were_held():
    doc = go(HEAD + ROWS + 'Total,,,,,,,"11,800"\n')
    assert values(doc) == {'stcg_111a': 1500, 'ltcg_112a': 10000, 'intraday_profit': 300, 'intraday_turnover': 300}
    assert all(f['use'] for f in doc['fields']) and doc['meta']['period'] == 'ay2026-27'
    assert {s['key']: D(s['gain']) for s in doc['sold']} == {'stcg_111a': 1500, 'ltcg_112a': 10000}
    assert doc['check'] == {'read': 4, 'left_out': 0, 'total': '11800.00', 'file_total': '11800.00', 'agrees': True}


def test_a_total_that_does_not_match_is_not_used():
    doc = go(HEAD + ROWS + 'Total,,,,,,,"12,900"\n')
    assert not any(f['use'] for f in doc['fields']) and not doc['check']['agrees']
    assert any('₹12,900' in w and '₹11,800' in w for w in doc['warnings'])


def test_rows_that_cannot_be_read_are_never_dropped_quietly():
    doc = go(HEAD + ROWS + 'OMEGA,INE000E01001,1,01-04-2025,"1,000",09-09-2025,pending,pending\n')
    assert not any(f['use'] for f in doc['fields'])
    assert any('1 row' in w and 'OMEGA' in w for w in doc['warnings'])


def test_gain_is_worked_out_when_the_file_has_no_gain_column():
    text = '\n'.join(line.rsplit(',', 1)[0] if line.count(',') > 6 and 'Ltd' not in line and '"' not in line[-8:] else line for line in HEAD.splitlines()) + '\n'
    body = text.replace(',Net Gain', '') + 'ALPHA,INE000A01001,10,10-01-2025,10000,10-08-2025,12000\n'
    assert values(go(body)) == {'stcg_111a': 2000}


def test_sales_of_another_year_are_left_out_and_counted():
    doc = go(HEAD + ROWS + 'OLD,INE000F01001,1,01-01-2024,100,10-02-2025,900,800\n')
    assert values(doc)['stcg_111a'] == 1500 and doc['check']['left_out'] == 1
    assert any('1 sale' in w and 'another year' in w for w in doc['warnings'])
    with pytest.raises(ReportFailure, match='none of its sales'):
        go(HEAD + ROWS, period='ty2026-27')


def test_a_company_called_total_is_a_sale_and_not_a_total():
    doc = go(HEAD + ROWS + 'TOTAL ENERGIES,INE000T01001,1,10-01-2025,100,10-08-2025,150,50\nGrand Total,,,,,,,"11,850"\n')
    assert values(doc)['stcg_111a'] == 1550 and doc['check']['agrees'] and doc['check']['read'] == 5


def test_month_first_and_written_dates():
    us = 'Symbol,Buy Date,Buy Value,Sell Date,Sell Value,Profit\nA,01/25/2025,100,08/09/2025,150,50\nB,03/02/2024,100,06/15/2025,300,200\n'
    assert values(go(us)) == {'stcg_111a': 50, 'ltcg_112a': 200}
    words = 'Symbol,Buy Date,Buy Value,Sell Date,Sell Value,Profit\nA,25-Jan-2025,100,9 Aug 25,150,50\n'
    assert values(go(words)) == {'stcg_111a': 50}


def test_dates_that_could_be_read_two_ways_are_refused():
    both = 'Symbol,Buy Date,Buy Value,Sell Date,Sell Value,Profit\nA,01/25/2025,100,08/09/2025,150,50\nB,25/01/2025,100,06/05/2025,300,200\n'
    with pytest.raises(ReportFailure, match='dates'):
        go(both)


def test_a_long_or_short_column_works_without_dates():
    text = 'Scheme Name,Units,Term,Realised Gain\nFund A,10,Short Term,100\nFund B,10,LTCG,900\n'
    assert values(go(text)) == {'stcg_111a': 100, 'ltcg_112a': 900}
    two = 'Scheme Name,Units,Short Term Gain,Long Term Gain\nFund A,10,100,0\nFund B,10,0,900\n'
    assert values(go(two)) == {'stcg_111a': 100, 'ltcg_112a': 900}
    with pytest.raises(ReportFailure, match='how long'):
        go('Scheme Name,Units,Realised Gain\nFund A,10,100\n')


def test_futures_crypto_and_dividends():
    fno = 'Contract,Qty,Realised P&L\nNIFTY24,50,-500\nBANK25,15,300\n'
    assert values(go(fno, 'fno')) == {'fno_profit': -200, 'fno_turnover': 800}
    coin = 'Coin,Buy Date,Buy Value,Sell Date,Sell Value,Gain,TDS\nBTC,01-01-2025,100,01-06-2025,400,300,4\nETH,01-01-2025,500,01-06-2025,400,-100,4\n'
    assert values(go(coin, 'crypto')) == {'vda_profit': 300, 'tds': 8}
    assert values(go('Company,Payment Date,Net Income\nA,01-06-2025,250\n', 'dividends', gain=2, sold=1)) == {'dividends': 250}


def test_two_columns_for_one_thing_are_refused():
    with pytest.raises(ReportFailure, match='same column'):
        go(HEAD + ROWS, cost=7)


def test_through_the_app(tmp_path):
    from fastapi.testclient import TestClient
    from urllib.parse import quote
    from api.app import create_app
    client = TestClient(create_app(tmp_path / 'v.vault'), base_url='http://127.0.0.1')
    head = {'X-ITR-Token': client.get('/api/session').json()['token'], 'X-File-Name': 'x.csv', 'Content-Type': 'application/octet-stream'}
    body = (HEAD + ROWS).encode()
    first = client.post('/api/documents/extract', content=body, headers=head)
    assert first.status_code == 422 and first.json()['code'] == 'unknown_report'
    table = client.post('/api/documents/columns', content=body, headers=head).json()['tables'][0]
    choice = {'table': table['id'], 'what': 'equity', 'columns': table['guess'], 'period': 'ay2026-27', 'broker': 'Some Broker'}
    doc = client.post('/api/documents/columns', content=body, headers={**head, 'X-Columns': quote(json.dumps(choice))})
    assert doc.status_code == 200 and doc.json()['broker'] == 'Some Broker' and len(doc.json()['sha256']) == 64
    bad = client.post('/api/documents/columns', content=body, headers={**head, 'X-Columns': quote('{"table": 99}')})
    assert bad.status_code == 422
