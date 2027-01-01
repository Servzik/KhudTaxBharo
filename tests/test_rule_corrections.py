"""Corrections made in December 2026, each with its hand-worked answer.

"Rule n" is the department's published validation rule for ITR-3, AY 2026-27
(itr_mapping/ay2026-27/official).
"""
from datetime import date
from decimal import Decimal as D

import pytest

from api.rules import load_pack
from engine.compute import compute
from engine.models import ReturnData
from engine.planner import plan

EVIDENCE = {'source': 'synthetic review case', 'confirmed': True}


def ret(values, answers=None, period='ay2026-27', extra=None, **profile):
    rows = [(k, v, None) for k, v in values.items()] if isinstance(values, dict) else values
    facts = dict(period=period, residency='ROR', residency_confirmed=True, income_complete=True, reconciliation_complete=True, audit='no', filing_required='yes',
                 business_expenses_reviewed=True, filing_date='2026-07-31', return_kind='original')
    facts.update(profile)
    return ReturnData.model_validate({'profile': facts, 'guide': {'answers': answers or {}}, **(extra or {}),
                                      'entries': [{'category': k, 'amount': str(v), 'date': d, 'evidence': EVIDENCE} for k, v, d in rows]})


def run(values, answers=None, today=None, **kw):
    data = ret(values, answers, **kw)
    return compute(data, load_pack(data.profile.period), date.fromisoformat(today) if today else data.profile.filing_date)


def amount(result, regime, key):
    return D(next(x['amount'] for x in result['regimes'][regime]['trace'] if x['id'] == key))


def inputs(result, regime, key):
    return next(x['inputs'] for x in result['regimes'][regime]['trace'] if x['id'] == key)


def tax(result, regime='new'):
    return D(result['regimes'][regime]['annual_tax'])


def sale(asset, bought, sold, value, cost, **more):
    return {'asset': asset, 'bought': bought, 'sold': sold, 'sale_value': str(value), 'cost': str(cost), **more}


# ---------------------------------------------------------------- losses

def test_business_loss_is_set_off_against_long_term_share_gains():
    """Rule 580: the whole business loss is set off against any head when there is income to absorb it."""
    r = run({'salary': 1575000, 'fno_profit': -300000, 'fno_turnover': 900000, 'ltcg_112a': 425000, 'tds': 150000})
    # Gain left 4,25,000 - 3,00,000 = 1,25,000, which is exempt. Salary 15,00,000: 1,05,000 + 4%.
    assert tax(r) == 109200
    assert D(r['regimes']['new']['estimated_balance']) == -40800
    assert D(r['business_losses']['carried_forward']) == 0


def test_business_loss_is_set_off_against_short_term_share_gains():
    r = run({'fno_profit': -500000, 'fno_turnover': 900000, 'stcg_111a': 800000, 'tds': 90000})
    assert tax(r) == 0   # 3,00,000 of gain is left, under the basic exemption
    assert D(r['regimes']['new']['estimated_balance']) == -90000


def test_business_loss_never_reduces_salary_or_crypto():
    r = run({'salary': 1575000, 'fno_profit': -300000, 'fno_turnover': 900000, 'vda_profit': 100000})
    assert amount(r, 'new', 'total_income') == 1600000
    assert D(r['business_losses']['carried_forward']) == 300000


def test_house_loss_is_set_off_against_share_gains_in_the_old_regime():
    """Rule 577: the whole house-property loss goes against any head when there is income to absorb it."""
    r = run({'self_interest': 200000, 'stcg_111a': 1000000}, self_loan_eligible=True)
    # (10,00,000 - 2,00,000 - 2,50,000 unused exemption) x 20% = 1,10,000 + 4%
    assert tax(r, 'old') == 114400
    assert D(r['regimes']['old']['house_loss_unabsorbed']) == 0


@pytest.mark.parametrize('salary, expected', [(575000, 0), (1475000, 145600)])
@pytest.mark.parametrize('loss', ['earlier', 'current'])
def test_short_term_loss_goes_where_it_saves_most(salary, expected, loss):
    """Sections 70 and 74 set no order, and the return has a column for each kind of gain."""
    rows = [('salary', salary, None), ('stcg_111a', 300000, None), ('foreign_stcg', 300000, None)]
    rows.append(('bf_stcl', 300000, None) if loss == 'earlier' else ('stcg_other', -300000, None))
    r = run(rows, {'bf_on_time': 'yes'})
    assert tax(r) == expected


def test_short_term_loss_still_goes_to_slab_gains_when_that_is_better():
    # At 30% on slab income, using the loss there beats 20% on listed shares.
    r = run({'salary': 3075000, 'stcg_111a': 300000, 'stcg_other': 300000, 'bf_stcl': 300000}, {'bf_on_time': 'yes'})
    used = inputs(r, 'new', 'capital_gains')['losses']['brought_forward']['used']
    assert [(x['target'], D(x['amount'])) for x in used] == [('stcg_other', 300000)]


def test_intraday_costs_stay_with_the_intraday_business():
    r = run({'intraday_profit': -100000, 'intraday_turnover': 200000, 'trading_expenses': 20000, 'deposit_interest': 500000})
    assert amount(r, 'new', 'total_income') == 500000
    assert D(r['business_losses']['speculative_carried_forward']) == 120000


def test_house_loss_from_earlier_years_reduces_house_income_only():
    # Rent 6,00,000 less 30% = 4,20,000, less the 1,50,000 loss = 2,70,000
    r = run({'salary': 1500000, 'rent_annual_value': 600000, 'bf_house_loss': 150000})
    assert amount(r, 'old', 'hp_allowed') == 270000
    alone = run({'salary': 1500000, 'bf_house_loss': 150000})
    assert amount(alone, 'old', 'hp_allowed') == 0
    assert D(alone['regimes']['old']['house_loss_bf_left']) == 150000


def test_loss_warning_uses_the_audit_due_date():
    r = run({'fno_profit': -500000, 'fno_turnover': 110000000}, audit='unconfirmed', filing_date='2026-10-15')
    assert r['due_date'] == '2026-11-21'
    assert not any('can only be carried forward from a return filed by the due date' in w for w in r['warnings'])


# ---------------------------------------------------------------- gains

def test_each_property_chooses_its_own_method():
    """Rule 470: the tax to be ignored is added up property by property."""
    r = run({'salary': 575000}, extra={'sales': [sale('house', '2023-06-01', '2025-09-10', 7000000, 5000000), sale('land', '2010-06-01', '2025-10-10', 2500000, 1000000)]})
    # House, plain: 20,00,000 x 12.5% = 2,50,000. Land, indexed: (25,00,000 - 10,00,000 x 376/167) x 20% = 49,701
    assert D(inputs(r, 'new', 'special_tax')['tax_by_category']['112']) == 299701


def test_value_of_31_january_2018_needs_stt():
    r = run({'salary': 2475000}, extra={'sales': [sale('listed_equity', '2017-01-31', '2025-06-10', 900000, 100000, fmv='400000', stt_paid=False)]})
    assert D(inputs(r, 'new', 'special_tax')['tax_by_category']['112']) == 100000   # 8,00,000 x 12.5%
    without = run({'salary': 2475000}, extra={'sales': [sale('listed_equity', '2017-01-31', '2025-06-10', 900000, 100000, stt_paid=False)]})
    assert not any('31 Jan 2018' in b for b in without['blockers'])


def test_listed_bond_is_long_term_after_12_months():
    r = run({'salary': 2475000}, extra={'sales': [sale('other', '2024-05-01', '2025-07-10', 300000, 200000, listed=True)]})
    assert r['sales'][0]['term'] == 'long'
    assert tax(r) == 325000


def test_property_tax_shows_what_the_departments_form_may_charge():
    """The return works out the ignored tax before the unused exemption, so the portal may ask for more."""
    r = run({'savings_interest': 4000}, extra={'sales': [sale('house', '2010-06-01', '2025-09-10', '1029275.50', '289275.50')]})
    assert tax(r) == 0
    note = next(w for w in r['warnings'] if '20% with indexation' in w)
    assert '₹27,139' in note


# ---------------------------------------------------------------- surcharge

def test_higher_surcharge_tiers_leave_out_gains_and_dividends():
    r = run({'salary': 10075000, 'ltcg_112a': 15000000})
    assert D(inputs(r, 'new', 'surcharge')['rate']) == D('0.15')
    assert tax(r) == 5309492   # (25,80,000 + 18,59,375) + 15% + 4%
    dividends = run({'salary': 15075000, 'dividends': 6000000})
    assert amount(dividends, 'new', 'surcharge') == 882000
    old = run({'salary': 30050000, 'ltcg_112a': 30000000})
    assert D(inputs(old, 'old', 'surcharge')['rate']) == D('0.25')


def test_crypto_still_counts_towards_the_higher_tiers():
    r = run({'salary': 10075000, 'vda_profit': 15000000})
    assert D(inputs(r, 'new', 'surcharge')['rate']) == D('0.25')


def test_surcharge_relief_with_agricultural_income():
    r = run({'salary': 5175000, 'agri_income': 1000000})
    # Tax 13,20,000. At exactly 50 lakh it is 12,90,000, so tax + surcharge stops at 13,90,000.
    assert amount(r, 'new', 'surcharge') == 70000
    assert tax(r) == 1445600


def test_agricultural_income_is_not_mistaken_for_dividends():
    r = run({'salary': 30075000, 'agri_income': 1000000})
    assert D(inputs(r, 'new', 'surcharge')['capped_tax']) == 0
    assert tax(r) == 11427000


@pytest.mark.parametrize('salary', range(5070000, 5400000, 30000))
def test_tax_never_falls_when_income_rises_past_a_surcharge_limit(salary):
    low, high = (run({'salary': s, 'agri_income': 2000000}) for s in (salary, salary + 30000))
    for regime in ('new', 'old'):
        assert amount(low, regime, 'surcharge') >= 0
        assert tax(high, regime) >= tax(low, regime)


# ---------------------------------------------------------------- credits and relief

def test_foreign_credit_is_limited_to_tax_on_the_dividends_it_was_paid_on():
    """Rule 128(5): each source of income has its own limit."""
    data = ret({'salary': 1675000, 'foreign_dividends': 200000, 'foreign_stcg': 700000}, {'form67': 'yes', 'assets_reviewed': 'broker'}, foreign_tax_reviewed=True)
    data.guide.overseas_withholding = D(50000)
    r = compute(data, load_pack('ay2026-27'), date(2026, 7, 31))
    assert D(r['regimes']['new']['foreign_credit']) == 27456   # 2,00,000 x (3,43,200 / 25,00,000)


def test_two_arrears_rows_for_one_year_are_one_year():
    row = {'fy0': 2022, 'income': '900000', 'regime': 'old'}
    split = run({'salary': 2675000}, {'form10e': 'yes'}, extra={'arrears': [{**row, 'amount': '100000'}, {**row, 'amount': '100000'}]})
    single = run({'salary': 2675000}, {'form10e': 'yes'}, extra={'arrears': [{**row, 'amount': '200000'}]})
    assert D(split['regimes']['new']['relief_89']) == D(single['regimes']['new']['relief_89']) == 10400


def test_two_arrears_rows_for_one_year_must_agree():
    rows = [{'fy0': 2022, 'amount': '100000', 'income': '900000', 'regime': 'old'}, {'fy0': 2022, 'amount': '100000', 'income': '800000', 'regime': 'old'}]
    r = run({'salary': 2675000}, {'form10e': 'yes'}, extra={'arrears': rows})
    assert any('FY 2022-23' in b and 'same' in b for b in r['blockers'])


def test_a_statement_total_does_not_wipe_out_arrears_relief():
    arrears = {'arrears': [{'fy0': 2022, 'amount': '300000', 'income': '600000', 'regime': 'old'}]}
    data = ret({'salary': 1575000}, {'form10e': 'yes'}, extra=arrears)
    seen = data.entries[0].model_copy(update={'id': 'seen', 'role': 'observation'})
    data.entries.insert(0, seen)
    r = compute(data, load_pack('ay2026-27'), date(2026, 7, 31))
    assert D(r['regimes']['new']['relief_89']) == 46800


def test_health_insurance_limit_counts_a_senior_in_the_family():
    """Rules 697 and 700: 25,000, or 50,000 with a senior citizen in the family."""
    values = {'salary': 1500000, '80d_self': 48000}
    assert D(inputs(run(values), 'old', 'deductions')['80D_self']) == 25000
    r = run(values, {'senior_family': 'yes'})
    assert D(inputs(r, 'old', 'deductions')['80D_self']) == 48000
    assert tax(r, 'old') == 242424


# ---------------------------------------------------------------- interest

def test_tax_paid_before_filing_stops_interest():
    """Section 234B(2) with 140A: a payment clears interest first, then tax, and interest runs only on what is left."""
    r = run([('salary', 2075000, None), ('self_assessment', 220584, '2026-04-20')])
    assert amount(r, 'new', 'interest_234b') == 2080      # April only
    assert amount(r, 'new', 'interest_234c') == 10504
    assert D(r['regimes']['new']['estimated_balance']) == 0
    assert not any('split between tax, interest and fee' in b for b in r['blockers'])


def test_tax_paid_by_the_due_date_stops_late_filing_interest():
    """CBDT Circular 2/2015."""
    r = run([('salary', 2075000, None), ('self_assessment', 226824, '2026-07-25')], filing_date='2026-08-10', return_kind='belated')
    assert amount(r, 'new', 'interest_234a') == 0
    assert amount(r, 'new', 'interest_234b') == 8320      # April to July
    assert D(r['regimes']['new']['estimated_balance']) == 5000   # only the late fee


def test_part_payment_leaves_interest_on_the_rest():
    r = run([('salary', 2075000, None), ('self_assessment', 100000, '2026-04-20')])
    # 1,00,000 clears 10,504 + 2,080 of interest and 87,416 of tax. 1,20,500 x 1% x 3 months more.
    assert amount(r, 'new', 'interest_234b') == 2080 + 3615
    assert D(r['regimes']['new']['estimated_balance']) == 124200


# ---------------------------------------------------------------- audit, books and forms

def test_profession_declaring_less_than_half_needs_an_audit():
    """Sections 44ADA(4) and 44AB(d)."""
    facts = dict(business_mode='actual', eligible_profession_confirmed=True, audit='unconfirmed')
    r = run({'freelance_receipts': 4000000, 'freelance_expenses': 2500000}, **facts)
    assert r['audit']['applies'] and '44AB(d)' in ' '.join(r['audit']['reasons'])
    assert r['due_date'] == '2026-11-21'
    half = run({'freelance_receipts': 4000000, 'freelance_expenses': 2000000}, **facts)
    assert not half['audit']['applies'] and half['due_date'] == '2026-08-31'
    small = run({'freelance_receipts': 500000, 'freelance_expenses': 300000}, **facts)
    assert not small['audit']['applies']   # income is under the basic exemption
    loss = run({'freelance_receipts': 500000, 'freelance_expenses': 700000, 'deposit_interest': 1200000}, **facts)
    assert loss['audit']['applies']


def test_app_asks_about_the_profession_when_the_audit_depends_on_it():
    values, facts = {'freelance_receipts': 4000000, 'freelance_expenses': 2500000}, dict(business_mode='actual', audit='unconfirmed')
    assert any('listed professions' in b for b in run(values, **facts)['blockers'])
    r = run(values, {'eligible': 'no'}, **facts)
    assert not r['audit']['applies'] and not any('listed professions' in b for b in r['blockers'])


def test_leaving_44ad_brings_an_audit_only_above_the_exemption():
    low = run({'fno_profit': 200000, 'fno_turnover': 3000000}, {'ad_optout': 'yes'}, audit='unconfirmed')
    assert not low['audit']['applies'] and low['due_date'] == '2026-08-31'
    high = run({'fno_profit': 900000, 'fno_turnover': 3000000}, {'ad_optout': 'yes'}, audit='unconfirmed')
    assert high['audit']['applies'] and high['due_date'] == '2026-11-21'


def test_shop_above_the_44ad_limit_is_tested_for_audit():
    """Rules 135 and 138."""
    r = run({'business_turnover': 25000000, 'business_cash_turnover': 1300000}, {'cash_share': 'high'}, business_44ad_confirmed=True, audit='unconfirmed')
    assert r['audit']['applies'] and D(r['audit']['turnover']) == 25000000 and r['due_date'] == '2026-11-21'
    inside = run({'business_turnover': 19000000}, business_44ad_confirmed=True, audit='unconfirmed')
    assert not inside['audit']['applies']


def test_listed_professions_keep_books():
    """Section 44AA(1) has no income limit for them."""
    r = run({'freelance_receipts': 2000000, 'freelance_expenses': 1850000}, business_mode='actual', eligible_profession_confirmed=True)
    assert r['audit']['books']


@pytest.mark.parametrize('values, facts', [({'business_turnover': 20000000}, dict(business_44ad_confirmed=True)),
                                           ({'freelance_receipts': 2000000}, dict(business_mode='44ada', eligible_profession_confirmed=True))])
def test_non_residents_cannot_use_the_presumptive_schemes(values, facts):
    """Rule 120, and the words "resident in India" in both sections."""
    r = run(values, residency='NR', **facts)
    assert any('only for residents' in b for b in r['blockers'])
    assert not any('only for residents' in b for b in run(values, residency='RNOR', **facts)['blockers'])


def test_house_loss_to_carry_forward_needs_itr2():
    values = {'salary': 1500000, '80c': 150000, 'self_interest': 200000, 'rent_annual_value': 100000, 'let_interest': 170000}
    r = run(values, self_loan_eligible=True, old_election_confirmed=True, old_election_reference='x')
    assert r['form'] == 'ITR-2'
    assert any('carried forward' in x for x in r['form_reasons'])


def test_form_limit_uses_the_regime_being_filed():
    values = {'salary': 5200000, '80c': 150000, '80ccd1b': 50000}
    assert run(values)['form'] == 'ITR-2'
    assert run(values, old_election_confirmed=True, old_election_reference='x')['form'] == 'ITR-1 candidate'


# ---------------------------------------------------------------- old regime after the due date

OLD = {'salary': 1500000, '80c': 150000, '80ccd1b': 50000, '80d_self': 25000, 'self_interest': 200000, 'hra_received': 300000, 'rent_paid': 360000, 'hra_salary': 600000}
OLD_FACTS = dict(self_loan_eligible=True, hra_city='Mumbai', hra_same_period_confirmed=True, landlord_relationship='unrelated', old_election_confirmed=True, old_election_reference='x')


def test_revised_return_keeps_the_old_regime():
    """Rule 36: the regime must not change in a revised return filed after the due date."""
    r = run(OLD, {'first_return': 'old'}, filing_date='2026-12-15', return_kind='revised', **OLD_FACTS)
    assert r['comparison_choice'] == 'old' and tax(r, 'old') == 59800
    assert not any('must use the new regime' in b for b in r['blockers'])
    late = run(OLD, {'first_return': 'new'}, filing_date='2026-12-15', return_kind='revised', **OLD_FACTS)
    assert late['comparison_choice'] == 'new'
    unsure = run(OLD, filing_date='2026-12-15', return_kind='revised', **OLD_FACTS)
    assert any('first return' in b for b in unsure['blockers'])


def test_updated_return_keeps_the_old_regime():
    updated = {'updated': {'earlier_return': 'yes', 'earlier_tax': '59800', 'earlier_tax_paid': '0', 'barred': 'no', 'reviewed': True}}
    r = run({**OLD, 'deposit_interest': 100000, 'tds': 59800}, {'first_return': 'old'}, extra=updated, filing_date='2027-06-15', return_kind='updated', **OLD_FACTS)
    # Income 8,25,000: 77,500 + 4% = 80,600, less 59,800 already covered
    assert D(r['updated_return']['tax']) == 20800


def test_earlier_form_10iea_covers_a_late_business_return():
    """Section 115BAC(6)(i): the option, once used, applies to later years."""
    values, facts = {**OLD, 'fno_profit': 100000, 'fno_turnover': 900000}, dict(filing_date='2026-12-15', return_kind='belated', **OLD_FACTS)
    assert run(values, {'iea_earlier': 'yes'}, **facts)['comparison_choice'] == 'old'
    assert run(values, **facts)['comparison_choice'] == 'new'
    assert run(OLD, {'iea_earlier': 'yes'}, **facts)['comparison_choice'] == 'new'   # no business income: the choice is made each year


# ================================================================ what the app tells people

def advise(values, answers=None, today=None, **kw):
    data = ret(values, answers, **kw)
    day = date.fromisoformat(today) if today else data.profile.filing_date
    pack = load_pack(data.profile.period)
    result = compute(data, pack, day)
    return plan(data, result, pack, day)


def text_of(p):
    return ' '.join(str(x) for x in (p['deadline'], p['filing_steps'], p['savings'], p['advance']))


@pytest.mark.parametrize('today', ['2026-12-28', '2027-02-10'])
def test_revising_is_offered_until_31_march(today):
    p = advise({'salary': 1500000, 'deposit_interest': 200000, 'tds': 90000}, return_kind='revised', filing_date=today, today=today)
    assert p['deadline']['return_kind'] == 'revised' and p['deadline']['last_day'] == '2027-03-31'
    assert 'Only an updated return' not in text_of(p) and 'File a belated return' not in text_of(p)
    assert '139(5)' in str(p['filing_steps'])


def test_revising_after_31_march_leaves_the_updated_return():
    p = advise({'salary': 1500000}, return_kind='revised', filing_date='2027-04-10', today='2027-04-10')
    assert p['deadline']['stage'] == 'updated_only' and 'revise' in p['deadline']['headline']


def test_a_filed_revised_return_has_a_plan():
    p = advise({'salary': 1500000}, {'already_filed': 'yes'}, return_kind='revised', filing_date='2026-12-20', today='2026-12-28')
    assert p['deadline']['stage'] == 'filed' and p['filing_steps']


BUSINESSES = [({'fno_profit': 100000, 'fno_turnover': 900000}, {}), ({'business_turnover': 1000000}, dict(business_44ad_confirmed=True)),
              ({}, dict(extra={'vehicles': [{'reg_no': 'X', 'tons': '10', 'months': 12}]}))]


@pytest.mark.parametrize('values, facts', BUSINESSES)
def test_every_business_hears_about_form_10iea(values, facts):
    p = advise({**OLD, **values}, **{k: v for k, v in OLD_FACTS.items() if not k.startswith('old_')}, **facts)
    idea = next(x for x in p['savings'] if x['id'] == 'regime')
    assert 'Form 10-IEA' in idea['detail'] and 'in the ITR itself' not in idea['detail']
    assert 'Form 10-IEA' in p['regimes']['how'] and 'choose again every year' not in p['regimes']['how']


@pytest.mark.parametrize('values, facts', BUSINESSES)
def test_form_10iea_is_a_step_of_its_own(values, facts):
    p = advise({**OLD, **values}, **OLD_FACTS, **facts)
    order = [s['id'] for s in p['filing_steps']]
    assert order.index('form10iea') < order.index('fill')
    assert 'form10iea' not in [s['id'] for s in advise(OLD, **OLD_FACTS)['filing_steps']]


@pytest.mark.parametrize('values, facts', BUSINESSES[1:] + [({'rent_annual_value': 3000000}, dict(residency='NR'))])
def test_only_resident_seniors_without_a_business_skip_advance_tax(values, facts):
    """Section 207(2). The plan must agree with the interest the app itself charges."""
    p = advise({'deposit_interest': 2000000, **values}, age='senior', today='2025-12-01', **facts)
    assert p['advance']['needed']
    assert not advise({'deposit_interest': 2000000}, age='senior', today='2025-12-01')['advance']['needed']


def test_shop_with_trucks_pays_advance_tax_in_four_parts():
    p = advise({'business_turnover': 19000000, 'deposit_interest': 900000}, business_44ad_confirmed=True, today='2025-06-01', extra=BUSINESSES[2][1]['extra'])
    assert len(p['advance']['instalments']) == 4


@pytest.mark.parametrize('kind', ['belated', 'updated'])
def test_no_refund_is_promised_after_the_belated_window(kind):
    p = advise({'salary': 1100000, 'tds': 60000}, return_kind=kind, filing_date='2027-01-05', today='2027-01-05')
    words = text_of(p)
    assert 'should get a refund' not in words and '-₹' not in words
    assert 'Condonation' in words


def test_late_filers_are_not_told_to_use_lost_losses():
    late = dict(filing_date='2026-12-28', return_kind='belated')
    p = advise({'salary': 1100000, 'stcg_111a': -90000, 'tds': 60000}, **late)
    assert 'use_losses' not in [x['id'] for x in p['savings']]
    assert not [x for x in p['portal_values'] if x['schedule'] == 'Schedule CFL']
    trader = advise({'salary': 1100000, 'fno_profit': -90000, 'fno_turnover': 500000}, **late)
    assert 'cannot be carried forward' in str(trader['deadline']['consequences'])
    kept = advise({'salary': 1100000, 'stcg_111a': -90000}, filing_date='2026-07-20')
    assert 'use_losses' in [x['id'] for x in kept['savings']]


def test_earlier_losses_survive_a_late_return():
    p = advise({'salary': 1100000, 'bf_ltcl': 90000}, {'bf_on_time': 'yes'}, filing_date='2026-12-28', return_kind='belated')
    assert any('Earlier years' in x['item'] for x in p['portal_values'] if x['schedule'] == 'Schedule CFL')
    assert 'every return is filed' not in text_of(p)


def test_unpaid_tax_does_not_make_a_return_defective():
    words = text_of(advise({'salary': 2000000}))
    assert 'treated as defective' not in words and 'Pay Later' in words


def test_form_67_can_still_be_filed_after_the_return():
    """Rule 128(9), as amended by Notification 100/2022."""
    data = ret({'salary': 2500000, 'foreign_dividends': 200000}, {'form67': 'no'})
    data.guide.overseas_withholding = D(50000)
    data.guide.sources = ['salary', 'foreign']
    pack = load_pack('ay2026-27')
    p = plan(data, compute(data, pack, date(2026, 7, 31)), pack, date(2026, 7, 31))
    idea = next(x for x in p['savings'] if x['id'] == 'ftc')
    assert 'must be filed before' not in idea['caution'] and '31 Mar 2027' in idea['caution']


def test_nps_idea_fits_the_person():
    def idea(**kw):
        return next((x for x in advise({'salary': 3000000}, **kw)['savings'] if x['id'] == 'employer_nps'), None)
    # Basic pay is taken as half of the salary, 15 lakh. New regime: 14% of it, 2,10,000, less income at 30% + 4%
    assert idea()['saving'] == 65520
    old = idea(old_election_confirmed=True, old_election_reference='x')
    assert old['saving'] == 46800 and '10%' in old['detail']      # 10% of basic, 1,50,000
    assert idea(age='super_senior') is None


def test_tax_free_gain_idea_shows_no_saving_without_tax():
    find = lambda p: next(x for x in p['savings'] if x['id'] == 'ltcg_harvest')
    assert find(advise({'deposit_interest': 120000, 'stcg_111a': 1000}))['saving'] is None
    assert find(advise({'salary': 2500000, 'stcg_111a': 1000, 'bf_ltcl': 750000}, {'bf_on_time': 'yes'}))['saving'] is None
    assert find(advise({'salary': 2500000, 'stcg_111a': 1000}))['saving'] == 16250


def test_plan_survives_awkward_amounts():
    advise({'vda_profit': 726821, 'savings_interest': 419864, 'family_pension': 41965})


# ---------------------------------------------------------------- check my return

def notice(filed, computed, values, today='2026-12-28', **kw):
    from engine.check import FiledReturn, app_figures, review
    data = ret(values, **kw)
    pack = load_pack('ay2026-27')
    result = compute(data, pack, date.fromisoformat(today))
    mine = app_figures(result, 'new')
    figures = lambda change: {k: str(v) for k, v in {**mine, **change}.items()}
    doc = FiledReturn(kind='notice', form='ITR-1', period='ay2026-27', old_regime=False, filed=figures(filed), computed=figures(computed))
    return review(data, result, pack, doc, date.fromisoformat(today))


def test_notice_is_not_blamed_on_the_person_when_the_app_agrees_with_the_return():
    values = {'salary': 1500000, 'tds': 120000}
    r = notice({}, {'other_sources': 100000, 'total_income': 1525000, 'annual_tax': 116000, 'balance': 0}, values)
    words = str(r['findings']) + str(r['next'])
    assert 'Your return has more in it than this app' not in words and 'You may not have entered everything' not in words
    assert 'agrees with what you filed' in words and 'ectification' in words
    assert 'return ₹1,00,000' not in words   # that is the department's figure


def test_a_demand_says_how_interest_really_runs():
    r = notice({}, {'annual_tax': 200000, 'balance': 50000}, {'salary': 1500000, 'tds': 97500})
    words = ' '.join(r['next'])
    assert '1% a month' in words and 'Do one of these' not in words


# ---------------------------------------------------------------- non-residents' dividends

@pytest.mark.parametrize('values, new, old', [({'dividends': 500000}, 104000, 104000), ({'salary': 3075000, 'dividends': 500000}, 603200, None)])
def test_non_resident_dividends_are_taxed_at_a_flat_20_percent(values, new, old):
    """Section 115A(1)(a) (section 207 of the 2025 Act). No basic exemption and no deductions against them."""
    data = ret(values, residency='NR')
    r = compute(data, load_pack('ay2026-27'), date(2026, 7, 31))
    assert tax(r) == new and (old is None or tax(r, 'old') == old)
    assert amount(r, 'new', 'total_income') == sum(values.values()) - (75000 if 'salary' in values else 0)


@pytest.mark.parametrize('who', ['RNOR', 'ROR'])
def test_residents_pay_slab_rates_on_dividends(who):
    r = compute(ret({'dividends': 500000}, residency=who), load_pack('ay2026-27'), date(2026, 7, 31))
    assert tax(r) == 0


def test_non_resident_dividends_are_never_shown_as_final_without_the_rate():
    pack = load_pack('ay2026-27')
    pack['rules'].pop('nr_dividend_rate', None)
    r = compute(ret({'dividends': 500000}, residency='NR'), pack, date(2026, 7, 31))
    assert any('flat 20%' in b for b in r['blockers'])


def test_statement_adds_up_for_a_non_resident_with_dividends():
    from engine.planner import statement
    data, pack = ret({'salary': 3075000, 'dividends': 500000}, residency='NR'), load_pack('ay2026-27')
    r = compute(data, pack, date(2026, 7, 31))
    rows = statement(data, r, pack, 'new')
    assert sum(x['amount'] for x in rows if x['section'] == 'income' and x['kind'] == 'item') == amount(r, 'new', 'total_income')


@pytest.mark.parametrize('values, facts', [
    ({'salary': 1575000, 'fno_profit': -300000, 'fno_turnover': 900000, 'ltcg_112a': 425000}, {}),
    ({'salary': 800000, 'deposit_interest': 200000, 'fno_profit': -300000, 'fno_turnover': 900000, 'stcg_111a': 400000, 'bf_stcl': 50000}, {}),
    ({'self_interest': 200000, 'stcg_111a': 1000000, 'savings_interest': 50000}, dict(self_loan_eligible=True, old_election_confirmed=True, old_election_reference='x')),
    ({'salary': 900000, 'rent_annual_value': 600000, 'bf_house_loss': 150000, 'fno_profit': -500000, 'fno_turnover': 900000}, {})])
def test_statement_adds_up_when_losses_cross_heads(values, facts):
    from engine.planner import statement
    data, pack = ret(values, {'bf_on_time': 'yes'}, **facts), load_pack('ay2026-27')
    r = compute(data, pack, date(2026, 7, 31))
    regime = r['comparison_choice']
    rows = statement(data, r, pack, regime)
    assert sum(x['amount'] for x in rows if x['section'] == 'income' and x['kind'] == 'item') == amount(r, regime, 'total_income')


def test_new_act_taxes_non_resident_dividends_at_20_percent():
    r = run({'dividends': 500000}, period='ty2026-27', residency='NR', filing_date='2027-07-31')
    assert tax(r) == tax(r, 'old') == 104000


@pytest.mark.parametrize('period', ['ay2026-27', 'ty2026-27'])
def test_rule_notes_explain_the_rule_and_not_who_checked_it(period):
    pack = load_pack(period)
    assert not [k for k, v in pack['rules'].items() if 'Reviewed 20' in v.get('note', '')]
    if period == 'ay2026-27':
        assert pack['manifest']['status'] == 'verified'   # the approved files themselves are untouched


def test_audit_cases_have_until_21_november():
    """CBDT Circular 07/2026: the return moved from 31 October, and the audit report to 21 October."""
    facts = dict(business_mode='actual', eligible_profession_confirmed=True, audit='yes')
    values = {'freelance_receipts': 9000000, 'freelance_expenses': 3000000}
    r = run(values, filing_date='2026-11-15', **facts)
    assert r['due_date'] == '2026-11-21' and r['audit']['report_due'] == '2026-10-21'
    assert amount(r, 'new', 'interest_234a') == 0 and D(r['regimes']['new']['fees']) == 0
    late = run(values, filing_date='2026-11-22', return_kind='belated', **facts)
    assert D(late['regimes']['new']['fees']) == 5000


def test_rule_files_name_nobody():
    from api.rules import PACKS
    for folder in PACKS.values():
        for file in folder.glob('*.*'):
            text = file.read_text(encoding='utf-8')
            assert not [w for w in ('Claude', 'Servzik', 'delegated') if w in text], file.name


def test_approving_a_rule_keeps_the_evidence_and_no_name(tmp_path, monkeypatch):
    import json
    import shutil
    from api import rules as rules_module, rules_update as ru
    folder = tmp_path / 'ay2026-27'
    shutil.copytree(rules_module.PACKS['ay2026-27'], folder)
    monkeypatch.setitem(rules_module.PACKS, 'ay2026-27', folder)
    monkeypatch.setattr(ru, '_paths', lambda pack: (folder, tmp_path / 'backups', tmp_path / 'log.json'))
    ru.approve('ay2026-27', 'Some Person', 'section 115BB page', ['winnings_rate'], date(2026, 12, 28))
    note = json.loads((folder / 'capital_gains.yaml').read_text(encoding='utf-8'))['rules']['winnings_rate']['note']
    assert note.endswith('Checked 2026-12-28: section 115BB page') and 'Some Person' not in note
    assert 'Checked 2026' not in rules_module.load_pack('ay2026-27')['rules']['winnings_rate']['note']
