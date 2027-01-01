"""The ITR-1 draft that opens in the Income Tax Department's own filing tool.

Checked by hand in ITDe-Filing 2026 version 1.2.6 on 27 Dec 2026: a file in this shape imports, every screen fills,
and a total sent without its details is silently dropped. So income goes in with its details or no file is made;
credits that lack details are listed for the person to add in the tool.
"""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.rules import load_pack
from conftest import case
from engine.compute import compute
from engine.draft_file import Filer, NotReady, build

SCHEMA = json.loads((Path(__file__).parents[1] / 'itr_mapping/ay2026-27/official/ITR-1_2026_Main_V1.1.json').read_text(encoding='utf-8-sig'))
LATE = date(2026, 12, 27)
WHO = dict(first_name='Test', last_name='Sample', pan='AAAPS0000A', dob='1990-01-01')
# Left out on purpose. The software ID belongs to registered software makers, so the department's tool adds its own;
# the rest is typed in the tool, so KhudTaxBharo never asks for it.
LEFT_OUT = {'/CreationInfo/SWCreatedBy', '/CreationInfo/JSONCreatedBy', '/PersonalInfo/Address', '/PersonalInfo/SecondaryAdd', '/PersonalInfo/EmployerCategory',
            '/Verification/Declaration/FatherName', '/Verification/Place'}


def resolve(x):
    while '$ref' in x:
        x = SCHEMA['definitions'][x['$ref'].split('/')[-1]]
    return x


def problems(v, x, path=''):
    """What the official schema would reject."""
    x, out = resolve(x), []
    if 'properties' in x:
        out += [f'{path}/{k}: missing' for k in x.get('required', []) if k not in v and f'{path}/{k}' not in LEFT_OUT]
        for k, w in v.items():
            out += problems(w, x['properties'][k], f'{path}/{k}') if k in x['properties'] else [f'{path}/{k}: unknown']
        return out
    if x.get('type') == 'array':
        return [p for i, w in enumerate(v) for p in problems(w, x['items'], f'{path}[{i}]')]
    if 'enum' in x and v not in x['enum']:
        out.append(f'{path}: {v!r} is not a listed value')
    if 'pattern' in x and not re.fullmatch(x['pattern'], str(v)):
        out.append(f'{path}: {v!r} has the wrong shape')
    if x.get('type') == 'integer' and type(v) is not int:
        out.append(f'{path}: not a whole number')
    if type(v) is int and not x.get('minimum', v) <= v <= x.get('maximum', v):
        out.append(f'{path}: {v} is out of range')
    if isinstance(v, str) and not x.get('minLength', 0) <= len(v) <= x.get('maxLength', 10**6):
        out.append(f'{path}: wrong length')
    return out


def make(values, who=None, **profile):
    profile = {'filing_date': LATE, 'return_kind': 'belated', **profile}
    data, pack = case(values, **profile), load_pack(profile.get('period', 'ay2026-27'))
    return build(data, compute(data, pack, profile['filing_date']), Filer(**{**WHO, **(who or {})}), profile['filing_date'])


def form(made):
    return made['file']['ITR']['ITR1']


def clean(made):
    return problems(form(made), resolve(resolve(SCHEMA['properties']['ITR'])['properties']['ITR1']))


EMPLOYER = {'employer_tan': 'DELA00001A', 'employer_name': 'Test Employer', 'employer_tds': 150000}


def test_matches_the_file_that_was_checked_in_the_tool():
    f = form(make({'salary': 1800000, 'deposit_interest': 20000, 'ltcg_112a': 60000, 'tds': 150000}, {**EMPLOYER, 'ltcg_sale_value': 360000}))
    inc, tax = f['ITR1_IncomeDeductions'], f['ITR1_TaxComputation']
    assert (inc['GrossSalary'], inc['DeductionUs16'], inc['IncomeFromSal'], inc['IncomeOthSrc']) == (1800000, 75000, 1725000, 20000)
    assert inc['OthersInc'] == {'OthersIncDtlsOthSrc': [{'OthSrcNatureDesc': 'IFD', 'OthSrcOthAmount': 20000}]}
    assert (inc['GrossTotIncome'], inc['GrossTotIncomeIncLTCG112A'], inc['TotalIncome']) == (1745000, 1805000, 1805000)
    assert f['LTCG112A'] == {'TotSaleCnsdrn': 360000, 'TotCstAcqisn': 300000, 'LongCap112A': 60000}
    assert (tax['TotalTaxPayable'], tax['EducationCess'], tax['NetTaxLiability'], tax['IntrstPay']['LateFilingFee234F']) == (149000, 5960, 154960, 5000)
    assert f['TaxPaid']['TaxesPaid']['TDS'] == 150000 and f['TaxPaid']['BalTaxPayable'] == 10210


def test_every_kind_of_income_matches_what_the_tool_showed():
    made = make({'salary': 1800000, 'savings_interest': 4000, 'deposit_interest': 20000, 'family_pension': 90000, 'other_income': 12000, 'agri_income': 4000,
                 'ltcg_112a': 60000, 'employer_nps': 100000, 'nps_salary': 800000, 'tds': 150000}, {**EMPLOYER, 'ltcg_sale_value': 360000})
    inc, tax = form(made)['ITR1_IncomeDeductions'], form(made)['ITR1_TaxComputation']
    assert (inc['IncomeOthSrc'], inc['DeductionUs57iia'], inc['GrossTotIncomeIncLTCG112A'], inc['TotalIncome']) == (101000, 25000, 1886000, 1786000)
    assert (tax['TotalTaxPayable'], tax['EducationCess'], tax['NetTaxLiability']) == (145200, 5808, 151008)
    assert (tax['IntrstPay']['IntrstPayUs234A'], tax['IntrstPay']['LateFilingFee234F'], tax['TotTaxPlusIntrstPay']) == (50, 5000, 156058)
    assert made['expect'] == {'total_income': 1786000, 'tax': 151008, 'balance': 6060} and clean(made) == []


def test_says_to_choose_the_nature_of_employment_first():
    note = next(t for t in make({'salary': 900000})['todo'] if t['title'] == 'Nature of employment')
    assert 'deductions show ₹0' in note['where']          # seen in the tool: the section will not confirm without it


@pytest.mark.parametrize('values,who', [
    ({'salary': 900000}, {}),
    ({'salary': 1800000, 'savings_interest': 4000, 'deposit_interest': 20000, 'tds': 150000}, EMPLOYER),
    ({'salary': 1200000, 'family_pension': 90000, 'other_income': 12000, 'other_interest': 700, 'ltcg_112a': 125000}, {'ltcg_sale_value': 500000}),
    ({'salary': 1600000, 'employer_nps': 100000, 'nps_salary': 800000, 'agri_income': 4000}, {}),
])
def test_fits_the_official_schema(values, who):
    assert clean(make(values, who)) == []


def test_no_software_id_is_ever_claimed():
    made = make({'salary': 900000})
    assert not {'SWCreatedBy', 'JSONCreatedBy'} & set(form(made)['CreationInfo']) and not re.search(r'SW\d{8}', json.dumps(made))


def test_only_name_pan_and_birth_date_are_asked_for():
    info = form(make({'salary': 900000}))['PersonalInfo']
    assert info == {'AssesseeName': {'FirstName': 'TEST', 'SurNameOrOrgName': 'SAMPLE'}, 'PAN': 'AAAPS0000A', 'DOB': '1990-01-01'}


def test_unfinished_returns_are_refused():
    def attempt(change):
        data, pack = case({'salary': 900000, 'deposit_interest': 5000, 'advance_tax': 3000}, filing_date=LATE, return_kind='belated'), load_pack('ay2026-27')
        data.entries[2].date = date(2025, 12, 10)
        change(data)
        return build(data, compute(data, pack, LATE), Filer(**WHO), LATE)
    assert attempt(lambda d: None)
    for change in (lambda d: setattr(d.entries[1].evidence, 'confirmed', False),       # interest not confirmed, so not counted
                   lambda d: setattr(d.entries[2], 'date', None),                      # payment without its date
                   lambda d: setattr(d.profile, 'income_complete', False)):
        with pytest.raises(NotReady, match='finish'):
            attempt(change)


def test_a_credit_without_details_is_listed_not_sent():
    data, pack = case({'salary': 1800000, 'tds': 150000, 'tcs': 2000, 'advance_tax': 3000}, filing_date=LATE, return_kind='belated'), load_pack('ay2026-27')
    data.entries[3].date = date(2025, 12, 10)
    made = build(data, compute(data, pack, LATE), Filer(**WHO), LATE)
    paid = form(made)['TaxPaid']['TaxesPaid']
    assert set(paid.values()) == {0} and 'TDSonSalaries' not in form(made)
    todo = {t['title']: t['amount'] for t in made['todo']}
    assert todo['Tax deducted (TDS)'] == 150000 and todo['Tax collected (TCS)'] == 2000 and todo['Advance tax'] == 3000


def test_tds_beyond_the_employer_is_still_listed():
    made = make({'salary': 1800000, 'deposit_interest': 50000, 'tds': 155000}, EMPLOYER)
    assert form(made)['TaxPaid']['TaxesPaid']['TDS'] == 150000
    assert next(t['amount'] for t in made['todo'] if t['title'] == 'Tax deducted (TDS)') == 5000


def test_the_balance_in_the_file_matches_what_the_file_holds():
    f = form(make({'salary': 1800000, 'tds': 150000}))
    assert f['TaxPaid']['BalTaxPayable'] == round(f['ITR1_TaxComputation']['TotTaxPlusIntrstPay'], -1) and f['Refund']['RefundDue'] == 0


@pytest.mark.parametrize('values,profile,why', [
    ({'salary': 900000, 'rent_annual_value': 120000}, {}, 'house'),
    ({'salary': 900000, 'dividends': 5000}, {}, 'dividend'),
    ({'salary': 900000, 'stcg_111a': 5000}, {}, 'ITR-1'),
    ({'freelance_receipts': 900000}, {'business_mode': '44ada', 'eligible_profession_confirmed': True}, 'ITR-1'),
    ({'salary': 900000}, {'return_kind': 'revised'}, 'revised'),
    ({'salary': 900000}, {'period': 'ty2026-27', 'filing_date': date(2027, 7, 20), 'return_kind': 'original'}, 'published'),
    ({'salary': 900000, '80c': 150000}, {'filing_date': date(2026, 7, 20), 'return_kind': 'original', 'old_election_confirmed': True, 'old_election_reference': 'x'}, 'old regime'),
])
def test_refuses_rather_than_leave_income_out(values, profile, why):
    with pytest.raises(NotReady, match=why):
        make(values, **profile)


def test_share_gains_need_their_sale_value():
    with pytest.raises(NotReady, match='sale value'):
        make({'salary': 900000, 'ltcg_112a': 60000})
    with pytest.raises(NotReady, match='less than the gain'):
        make({'salary': 900000, 'ltcg_112a': 60000}, {'ltcg_sale_value': 1000})


def test_employer_tds_cannot_exceed_the_tds_entered():
    with pytest.raises(NotReady, match='more than'):
        make({'salary': 1800000, 'tds': 100000}, EMPLOYER)


@pytest.mark.parametrize('bad', [{'pan': 'ABCDE1234'}, {'pan': 'AAACS0000A'}, {'last_name': ''}, {'dob': '2099-01-01'}, {'employer_tan': '123'}])
def test_wrong_personal_details_are_refused(bad):
    with pytest.raises(ValueError):
        Filer(**{**WHO, **bad})


def test_on_time_and_late_returns_use_the_right_section():
    assert form(make({'salary': 900000}))['FilingStatus']['ReturnFileSec'] == 12
    assert form(make({'salary': 900000}, filing_date=date(2026, 7, 20), return_kind='original'))['FilingStatus']['ReturnFileSec'] == 11


def test_the_app_returns_the_file_and_keeps_no_personal_details(tmp_path, monkeypatch):
    class Today(date):                                     # the app asks for a new filing date once the old one has passed
        @classmethod
        def today(cls):
            return LATE
    monkeypatch.setattr('api.app.date', Today)
    client = TestClient(create_app(tmp_path / 'x.vault'), base_url='http://127.0.0.1')
    head = {'X-ITR-Token': client.get('/api/session').json()['token']}
    data = case({'salary': 900000}, filing_date=LATE, return_kind='belated').model_dump(mode='json')
    r = client.post('/api/draft-file', json={'data': data, 'filer': WHO}, headers=head)
    assert r.status_code == 200 and r.json()['file']['ITR']['ITR1']['PersonalInfo']['PAN'] == 'AAAPS0000A' and 'AAAPS0000A' not in r.json()['filename']
    assert 'AAAPS0000A' not in client.post('/api/preview', json=data, headers=head).text
    bad = client.post('/api/draft-file', json={'data': data, 'filer': {**WHO, 'pan': 'SECRET-1'}}, headers=head)
    assert bad.status_code == 422 and 'SECRET-1' not in bad.text
    house = {**data, 'entries': data['entries'] + case({'rent_annual_value': 1000}).model_dump(mode='json')['entries']}
    refused = client.post('/api/draft-file', json={'data': house, 'filer': WHO}, headers=head)
    assert refused.status_code == 400 and 'house' in refused.json()['detail']


def test_the_plan_offers_the_file_only_where_it_fits():
    from engine.planner import plan

    def offer(values, **profile):
        data, pack = case(values, **{'filing_date': LATE, 'return_kind': 'belated', **profile}), load_pack(profile.get('period', 'ay2026-27'))
        return plan(data, compute(data, pack, data.profile.filing_date), pack, data.profile.filing_date)['draft_file']
    assert offer({'salary': 900000, 'tds': 5000, 'ltcg_112a': 1000}) == {'ready': True, 'why': None, 'gain': 1000, 'tds': 5000, 'salary': 900000, 'sale_value': ''}
    house = offer({'salary': 900000, 'rent_annual_value': 120000})
    assert not house['ready'] and 'tenant' in house['why']
    assert offer({'salary': 900000, 'stcg_111a': 5000}) is None                         # needs ITR-2: nothing to offer yet
    assert offer({'salary': 900000}, period='ty2026-27', filing_date=date(2027, 7, 20), return_kind='original') is None
