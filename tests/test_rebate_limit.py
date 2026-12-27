"""New-regime rebate when gains, crypto or winnings lift total income above ₹12 lakh.

The department's calculator tests the ₹12 lakh limit on slab income only, and its ITR-1 (rule 191) and ITR-4
(rule 227) checks say "excluding LTCG". The Act, ITR-2 rule 484 and ITR-3 rule 988 say "total income". The app
leads with the department's figure and shows the higher one as a risk.
"""
import io
from datetime import date
from decimal import Decimal as D

import openpyxl
import pytest

from api.rules import load_pack
from api.worksheet import export_xlsx
from conftest import case
from engine.compute import compute
from engine.period import info
from engine.planner import plan

YEARS = ['ay2026-27', 'ty2026-27']


def run(period, values, **profile):
    data, pack = case(values, period=period, filing_date=date(info(period)['fy1'], 7, 31), **profile), load_pack(period)
    result = compute(data, pack, data.profile.filing_date)
    return result, plan(data, result, pack, data.profile.filing_date)


# income -> (tax on the department's calculator, 27 Dec 2026; extra tax if "total income" is read literally)
READ = [
    ({'other_interest': 1200000, 'ltcg_112a': 200000}, 9750, 62400),
    ({'other_interest': 1200000, 'ltcg_112a': 100000}, 0, 62400),        # within the 1.25 lakh exemption, still counted
    ({'other_interest': 1200000, 'stcg_111a': 20000}, 4160, 16640),
    ({'other_interest': 1200000, 'winnings': 50000}, 15600, 36400),
    ({'other_interest': 1210000, 'ltcg_112a': 200000}, 20150, 53560),
    ({'other_interest': 1270000, 'ltcg_other': 100000}, 85800, 520),
    ({'other_interest': 1000000, 'ltcg_other': 500000}, 65000, 41600),
]


@pytest.mark.parametrize('period', YEARS)
@pytest.mark.parametrize('income,tax,risk', READ)
def test_leads_with_the_departments_figure_and_keeps_the_risk(period, income, tax, risk):
    result, _ = run(period, income)
    new = result['regimes']['new']
    assert new['annual_tax'] == D(tax)
    assert new['rebate_risk'] == {'annual_tax': D(tax + risk), 'more': D(risk)}


@pytest.mark.parametrize('period', YEARS)
@pytest.mark.parametrize('income', [
    {'other_income': 1300000}, {'other_income': 1210000},                # no gains: one reading only
    {'other_interest': 900000, 'stcg_111a': 100000},                     # total within 12 lakh
    {'other_interest': 1280000, 'ltcg_other': 100000},                   # relief has run out on both readings
    {'other_interest': 300000, 'ltcg_other': 1500000},                   # no slab tax to rebate
])
def test_no_risk_when_both_readings_agree(period, income):
    assert run(period, income)[0]['regimes']['new']['rebate_risk'] is None


def test_crypto_gains_are_left_out_of_the_limit_too():
    new = run('ay2026-27', {'other_interest': 1200000, 'vda_profit': 100000})[0]['regimes']['new']
    assert new['annual_tax'] == D(31200) and new['rebate_risk']['more'] == D(62400)


def test_surcharge_is_part_of_the_risk():
    new = run('ay2026-27', {'other_interest': 1200000, 'ltcg_112a': 5000000})[0]['regimes']['new']
    assert abs(new['annual_tax'] - 697126) <= 2 and abs(new['rebate_risk']['more'] - 68640) <= 1


def test_old_regime_still_counts_every_income():
    old = run('ay2026-27', {'other_interest': 480000, 'stcg_111a': 100000})[0]['regimes']['old']
    assert next(l['amount'] for l in old['trace'] if l['id'] == 'rebate') == 0 and old['rebate_risk'] is None


def test_non_residents_get_no_rebate_and_no_risk_note():
    new = run('ay2026-27', {'other_interest': 1000000, 'ltcg_other': 500000}, residency='NR')[0]['regimes']['new']
    assert new['rebate_risk'] is None and next(l['amount'] for l in new['trace'] if l['id'] == 'rebate') == 0


# ---------------------------------------------------------------- what people are told

@pytest.mark.parametrize('period', YEARS)
def test_the_plan_explains_the_risk_in_plain_words(period):
    _, p = run(period, {'other_interest': 1000000, 'ltcg_other': 500000})
    note = p['rebate_note']
    assert '₹41,600' in note['title'] and '₹41,600' in note['text']
    assert 'total income' in note['text'] and 'portal' in note['text'] and 'CA' in note['text']
    assert run(period, {'other_income': 1300000})[1]['rebate_note'] is None


def test_no_risk_note_when_filing_under_the_old_regime():
    _, p = run('ay2026-27', {'other_interest': 1000000, 'ltcg_other': 500000}, old_election_confirmed=True, old_election_reference='Chosen in the return')
    assert p['rebate_note'] is None


def test_the_working_says_why_the_rebate_applies():
    def note(values):
        return next(r['note'] for r in run('ay2026-27', values)[1]['statement'] if 'rebate' in r['label'])
    assert 'Income at slab rates is up to ₹12,00,000' in note({'other_interest': 1000000, 'ltcg_other': 500000})
    assert 'just over ₹12,00,000' in note({'other_income': 1210000})


def test_warns_when_the_higher_reading_would_make_the_old_regime_cheaper():
    values = {'salary': 1275000, 'ltcg_112a': 200000, '80c': 150000, '80d_self': 25000, '80ccd1b': 50000, '80e': 400000}
    r, _ = run('ay2026-27', values)
    new, old = r['regimes']['new'], r['regimes']['old']
    assert new['annual_tax'] < old['annual_tax'] < new['rebate_risk']['annual_tax']
    assert any('old regime would be cheaper' in w for w in r['warnings'])


def test_the_exported_worksheet_carries_the_risk():
    data, pack = case({'other_interest': 1000000, 'ltcg_other': 500000}), load_pack('ay2026-27')
    result = compute(data, pack, data.profile.filing_date)
    result['plan'] = plan(data, result, pack, data.profile.filing_date)
    book = openpyxl.load_workbook(io.BytesIO(export_xlsx(data, result, 'new')))
    text = '\n'.join(str(c) for ws in book for row in ws.iter_rows(values_only=True) for c in row if c)
    assert 'You could be asked for about ₹41,600 more later' in text
