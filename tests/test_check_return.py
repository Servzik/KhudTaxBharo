"""Check my return: the app's figures next to a filed return or a tax notice, with each gap explained."""
from datetime import date
from decimal import Decimal as D

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.rules import load_pack
from conftest import case
from engine.check import FiledReturn, review
from engine.compute import compute
from tools.make_sample_documents import COMPUTED, FILED, PORTAL_PREFIX, itr3_lines, notice_lines, pdf

PACK, DAY = load_pack('ay2026-27'), date(2026, 7, 13)
INCOME = {'freelance_receipts': 2400000, 'stcg_111a': 40000, 'vda_profit': 10000, 'deposit_interest': 30000, 'tds': 42640}
FREELANCER = {'business_mode': '44ada', 'eligible_profession_confirmed': True, 'filing_date': DAY}


def doc(filed=FILED, computed=None, **extra):
    clean = lambda v: {k: D(x) for k, x in v.items() if k != 'crypto'}
    return FiledReturn(kind='notice' if computed else 'itr', form='ITR-3', period='ay2026-27', filed=clean(filed), computed=clean(computed) if computed else None, **extra)


def check(filed_doc, values=INCOME, profile=FREELANCER, today=date(2026, 12, 27), **kw):
    data = case(values, **profile)
    return review(data, compute(data, PACK, profile.get('filing_date', DAY)), PACK, filed_doc, today, **kw)


def text(r):
    return ' '.join([r['headline'], r['summary']] + [f['title'] + ' ' + f['text'] for f in r['findings']] + r['next'])


def test_a_return_that_matches_says_so():
    r = check(doc())
    assert r['matched'] == r['compared'] == len(r['rows']) and not r['findings'] and 'matches' in r['headline']


def test_crypto_is_part_of_capital_gains_on_the_form():
    row = next(x for x in check(doc())['rows'] if x['key'] == 'capital_gains')
    assert row['app'] == 50000 and row['status'] == 'match'


def test_an_accepted_notice_says_so():
    r = check(doc(FILED, FILED))
    assert 'accepted your return as filed' in r['headline'] and not r['findings']


def test_tax_the_department_did_not_find():
    r = check(doc(FILED, COMPUTED), compare_app=False)
    f = r['findings'][0]
    assert '₹8,000' in f['title'] and '26AS' in f['text'] and f['from'] == 'department'
    assert '₹8,000' in r['summary'] and '30 days' in ' '.join(r['next'])
    assert all(x['app'] is None for x in r['rows'])


@pytest.mark.parametrize('change,words', [
    ({'other_sources': 45000, 'total_income': 1295000, 'normal_tax': 66750, 'rebate': 21750, 'cess': 2240, 'annual_tax': 58240, 'balance': 15600}, ['₹15,000 more', 'AIS']),
    ({'foreign_credit': 0, 'balance': 2000}, ['foreign tax credit', 'Form 67']),
    ({'relief_89': 0, 'balance': 2000}, ['Form 10E']),
    ({'fees': 5000, 'balance': 5000}, ['late fee']),
])
def test_other_changes_by_the_department_are_explained(change, words):
    filed = {**FILED, **({'foreign_credit': 2000, 'payments': 40640} if 'foreign_credit' in change else {'relief_89': 2000, 'payments': 40640} if 'relief_89' in change else {})}
    out = text(check(doc(filed, {**filed, **change}), compare_app=False))
    assert all(w in out for w in words), out


def test_missing_income_points_to_its_question():
    r = check(doc(), {**INCOME, 'deposit_interest': 12000})
    f = next(x for x in r['findings'] if x['jump'] == 'interest')
    assert '₹18,000 less' in f['title'] and f['from'] == 'app' and len(r['findings']) == 1        # the tax lines only follow from it


def test_income_missing_only_in_the_app_never_suggests_revising_the_return():
    r = check(doc(), {**INCOME, 'deposit_interest': 12000, 'tds': 30000})
    assert len(r['findings']) == 2 and r['next'] == ['Your return has more in it than this app. Add what is missing here, then open the file again.']


def test_same_income_but_tax_paid_missing():
    r = check(doc(), {**INCOME, 'tds': 30000})
    assert [f['jump'] for f in r['findings']] == ['payments'] and '₹12,640' in r['findings'][0]['title']


def test_the_two_readings_of_the_rebate_limit_are_named():
    strict = {**FILED, 'rebate': 0, 'cess': 3020, 'annual_tax': 78520, 'balance': 35880}
    f = check(doc(strict))['findings'][0]
    assert 'rebate' in f['title'] and 'read in two ways' in f['text']


def test_a_few_rupees_of_interest_are_rounding():
    late = {**FREELANCER, 'filing_date': date(2026, 12, 27), 'return_kind': 'belated'}
    base = {r['key']: r['app'] for r in check(doc(), {**INCOME, 'tds': 38000}, late)['rows']}
    near = {**{k: int(v) for k, v in base.items()}, 'interest_234a': int(base['interest_234a']) + 3}
    r = check(doc(near), {**INCOME, 'tds': 38000}, late)
    assert not r['findings'] and next(x for x in r['rows'] if x['key'] == 'interest_234a')['status'] == 'close'


def test_correction_dates_and_fee_come_from_the_rules():
    before = ' '.join(check(doc(), {**INCOME, 'deposit_interest': 60000})['next'])
    assert '31 March 2027' in before and 'after 31 December 2026' in before
    late = ' '.join(check(doc(), {**INCOME, 'deposit_interest': 60000}, today=date(2027, 2, 1))['next'])
    assert '₹5,000' in late and '31 March 2027' in late
    assert '31 March 2027' not in ' '.join(check(doc(), {**INCOME, 'deposit_interest': 60000}, today=date(2027, 4, 2))['next'])


def test_the_app_is_compared_as_of_the_day_it_was_filed(tmp_path):
    client = TestClient(create_app(tmp_path / 'x.vault'), base_url='http://127.0.0.1')
    head = {'X-ITR-Token': client.get('/api/session').json()['token']}
    data = case(INCOME, **{**FREELANCER, 'filing_date': date(2026, 12, 27), 'return_kind': 'belated'}).model_dump(mode='json')
    filed = client.post('/api/filed-return', content=pdf(itr3_lines(FILED)), headers=head).json()
    out = client.post('/api/check-return', json={'data': data, 'filed': filed}, headers=head).json()
    assert out['matched'] == out['compared'] and next(x for x in out['rows'] if x['key'] == 'fees')['app'] == '0'


def test_regime_is_worked_out_from_the_tax_when_the_file_does_not_say():
    old = {'salary': 950000, 'deductions': 150000, 'total_income': 800000, 'normal_tax': 72500, 'cess': 2900, 'annual_tax': 75400, 'payments': 75400, 'balance': 0}
    values, profile = {'salary': 1000000, '80c': 150000, 'tds': 75400}, {'filing_date': DAY}
    r = check(doc(old), values, profile)
    assert r['regime'] == 'old' and r['matched'] == r['compared']
    assert check(doc())['regime'] == 'new'


def test_another_year_is_refused():
    data = case({'salary': 1}, period='ty2026-27', filing_date=date(2027, 7, 1))
    pack = load_pack('ty2026-27')
    with pytest.raises(ValueError, match='AY 2026'):
        review(data, compute(data, pack, date(2027, 7, 1)), pack, doc(), date(2027, 7, 1))


def test_through_the_app(tmp_path):
    client = TestClient(create_app(tmp_path / 'x.vault'), base_url='http://127.0.0.1')
    head = {'X-ITR-Token': client.get('/api/session').json()['token']}
    send = lambda body, **h: client.post('/api/filed-return', content=body, headers={**head, 'X-File-Name': 'Form_pdf.pdf', **h})
    r = send(PORTAL_PREFIX + pdf(itr3_lines(FILED)))
    assert r.status_code == 200 and r.json()['form'] == 'ITR-3'
    data = case(INCOME, **FREELANCER).model_dump(mode='json')
    out = client.post('/api/check-return', json={'data': data, 'filed': r.json()}, headers=head).json()
    assert out['matched'] == out['compared']
    locked = send(pdf(notice_lines(FILED, COMPUTED), 'abcde1234f01011990'))
    assert locked.status_code == 422 and locked.json()['code'] == 'password_required'
    opened = send(pdf(notice_lines(FILED, COMPUTED), 'abcde1234f01011990'), **{'X-PDF-Password': 'abcde1234f01011990'})
    only = client.post('/api/check-return', json={'data': data, 'filed': opened.json(), 'compare_app': False}, headers=head).json()
    assert '₹8,000' in only['findings'][0]['title']
