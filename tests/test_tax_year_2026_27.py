"""Tax year 2026-27: what the Income-tax Act, 2025 and the Income-tax Rules, 2026 change, and what they do not."""
import csv
import io
import json
import re
import shutil
import subprocess
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import openpyxl
import pytest

from api.rules import load_pack, suggested
from api.worksheet import export_xlsx
from engine.compute import compute, rules_confirmed
from engine.guided import GuidedUpdate, apply, describe
from engine.models import Entry, Evidence, ReturnData, Sale
from engine.period import CHANGES_2025, CROSSWALK_2025, FORMS_2026, TERMS_2025, info, law_text
from engine.planner import plan
from engine.sales import evaluate

ROOT = Path(__file__).resolve().parents[1]
AY, TY = load_pack('ay2026-27'), load_pack('ty2026-27')
FILING = {'ay2026-27': date(2026, 7, 20), 'ty2026-27': date(2027, 7, 20)}


def entry(category, amount, day=None):
    return Entry(category=category, amount=D(amount), date=day, evidence=Evidence(confirmed=True))


def ret(period, *entries, **profile):
    d = ReturnData(entries=list(entries))
    p = d.profile
    p.period, p.residency, p.residency_confirmed, p.filing_date, p.return_kind, p.audit, p.filing_required = period, 'ROR', True, FILING[period], 'original', 'no', 'yes'
    for k, v in profile.items():
        setattr(p, k, v)
    return d


def run(d):
    pack = load_pack(d.profile.period)
    r = compute(d, pack, FILING[d.profile.period])
    return r, plan(d, r, pack, FILING[d.profile.period])


# ---------------------------------------------------------------- the rules

def test_every_rule_names_its_section_and_an_official_page():
    waiting = TY['manifest']['waiting_rules']
    for k, r in TY['rules'].items():
        assert re.match(r'https://(www|wm)\.incometaxindia\.gov\.in/', r['source_url']) or k in waiting, k
        assert 'UNVERIFIED' not in r['legal_2025'], k
        assert (r['status'] == 'verified') == (k not in waiting), k
    assert sorted(waiting) == ['al_income_limit', 'fa_calendar_year']
    assert TY['manifest']['status'] == 'unverified' and rules_confirmed(TY)          # confirmed, but not approved: forms are awaited


def test_confirmed_means_only_the_listed_rules_are_open():
    pack = json.loads(json.dumps(TY))
    pack['rules']['vda_rate']['status'] = 'unverified'
    assert not rules_confirmed(pack)
    r = compute(ret('ty2026-27', entry('salary', '900000')), pack, FILING['ty2026-27'])
    assert any('UNVERIFIED' in c for c in r['cautions'])


def test_only_hra_cities_cii_and_dates_differ_from_last_year():
    # The flat rate on a non-resident's dividends is the same 20% in both years; AY 2026-27 gets it when its rules are next approved.
    assert set(TY['rules']) - set(AY['rules']) <= {'nr_dividend_rate'} and TY['rules']['nr_dividend_rate']['value'] == '0.20'
    differ = {k for k in AY['rules'] if TY['rules'][k]['value'] != AY['rules'][k]['value']}
    dates = {'assessment_start', 'audit_due', 'belated_end', 'business_due', 'fa_calendar_year', 'nonbusiness_due', 'revised_end', 'revised_fee_after'}
    assert differ == dates | {'cii', 'hra_metros', 'arrears_history'}
    assert TY['rules']['revised_end']['value'] == '2028-03-31' and TY['rules']['revised_fee_after']['value'] == '2027-12-31'


def test_crosswalk_file_matches_the_code():
    rows = list(csv.DictReader(io.StringIO((ROOT / 'rules/ita2025/ty2026-27/crosswalk.csv').read_text(encoding='utf-8'))))
    assert {r['old_section']: r['new_section'] for r in rows} == CROSSWALK_2025
    assert all(r['status'] == 'verified' and 'incometaxindia.gov.in' in r['source_url'] for r in rows)


# ---------------------------------------------------------------- the wording

WORDING = {
    'Rebate u/s 87A': 'Rebate u/s 156 (old 87A)',
    'Short-term gain on listed equity (111A)': 'Short-term gain on listed equity (196, old 111A)',
    'a late return (section 80)': 'a late return (section 121, old 80)',
    'File Form 67 before the return': 'File Form 44 (old Form 67) before the return',
    'Sheet “Form 67” sheet': 'Sheet “Form 67” sheet',                                   # the name of a sheet in the broker’s file
    'Schedule 112A': 'Schedule 112A',                                                     # schedule names wait for the forms
    'Eligible 80C / 80CCC / 80CCD(1)': 'Eligible 123 (old 80C / 80CCC / 80CCD(1))',
    '80CCD(2): employer’s NPS': '124(1) (old 80CCD(2)): employer’s NPS',
    'section 54 and 54F': 'section 82 (old 54) and 86 (old 54F)',
    'sold for ₹54,000 on day 148': 'sold for ₹54,000 on day 148',                       # plain numbers are left alone
    'old 87A': 'old 87A',
}


def test_new_names_appear_only_under_the_new_act():
    for old, new in WORDING.items():
        assert law_text(old, 'ty2026-27') == new
        assert law_text(old, 'ay2026-27') == old
        assert law_text(new, 'ty2026-27') == new                                         # never applied twice
    assert 'terms' not in info('ay2026-27') and FORMS_2026['Form 16'] == 'Form 130'


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
def test_the_screen_and_the_server_use_the_same_words():
    source = (ROOT / 'ui/guided.js').read_text(encoding='utf-8')
    code = source[source.index('let lawTerms=null'):source.index('new MutationObserver')]
    texts = list(WORDING) + list(WORDING.values()) + [x for f in describe(ReturnData())['fields'].values() for x in (f['label'], f['help'], f['destination'])]
    script = 'const state={guide:{period:{terms:' + json.dumps(TERMS_2025) + '}}};' + code + 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>console.log(JSON.stringify(JSON.parse(s).map(lawText))));'
    out = subprocess.run(['node', '-e', script], input=json.dumps(texts), capture_output=True, text=True, encoding='utf-8')
    assert out.returncode == 0, out.stderr[-800:]
    assert json.loads(out.stdout) == [law_text(t, 'ty2026-27') for t in texts]


# ---------------------------------------------------------------- what behaves differently

def finish(d, **answers):
    return apply(GuidedUpdate(data=d, step='finish', answers={'income_complete': 'yes', 'reconciled': 'yes', 'compare_old': 'yes', 'audit': 'no', 'filing_required': 'yes',
                                                              'return_kind': 'original', 'filing_date': d.profile.filing_date.isoformat(), **answers}))


def test_old_regime_with_business_income_needs_no_separate_form():
    rows = [entry('freelance_receipts', '4000000'), entry('80c', '150000')]
    kind = {'business_mode': '44ada', 'eligible_profession_confirmed': True}
    with pytest.raises(ValueError, match='Form 10-IEA'):
        finish(ret('ay2026-27', *rows, **kind), regime='old')
    d = finish(ret('ty2026-27', *rows, **kind), regime='old')
    r, p = run(d)
    assert r['comparison_choice'] == 'old' and d.profile.old_election_reference == 'Chosen in the return (Rule 136)'
    text = json.dumps({k: v for k, v in p.items() if k != 'period'}, default=str) + json.dumps(r, default=str)   # 'period' holds the note on what changed
    assert '10-IEA' not in text and 'No separate form is needed' in p['regimes']['how']
    late = ret('ty2026-27', *rows, **kind)                                                # still only in a return filed on time
    late.profile.old_election_confirmed, late.profile.old_election_reference = True, 'Chosen in the return (Rule 136)'
    late.profile.filing_date, late.profile.return_kind = date(2027, 10, 1), 'belated'
    r = compute(late, TY, date(2027, 10, 1))
    assert r['comparison_choice'] == 'new' and any('only be used in a return filed by the due date' in a for a in r['actions'])


def test_same_income_same_tax_except_hra_in_the_four_new_cities():
    rows = [entry('salary', '2500000'), entry('stcg_111a', '40000'), entry('ltcg_112a', '200000'), entry('vda_profit', '10000'),
            entry('hra_received', '600000'), entry('hra_salary', '1250000'), entry('rent_paid', '900000')]
    tax = {}
    for city in ('Mumbai', 'Bengaluru', 'Other'):
        for period in FILING:
            r, _ = run(ret(period, *rows, hra_city=city, hra_same_period_confirmed=True, landlord_relationship='unrelated'))
            tax[city, period] = (r['regimes']['new']['annual_tax'], r['regimes']['old']['annual_tax'])
    assert tax['Mumbai', 'ay2026-27'] == tax['Mumbai', 'ty2026-27'] and tax['Other', 'ay2026-27'] == tax['Other', 'ty2026-27']
    assert tax['Bengaluru', 'ay2026-27'] == tax['Other', 'ay2026-27'] and tax['Bengaluru', 'ty2026-27'] == tax['Mumbai', 'ty2026-27']
    # 6,00,000 exempt instead of 5,00,000 (40% of 12.5L), at 30% plus cess: 31,200 less.
    assert tax['Bengaluru', 'ay2026-27'][1] - tax['Bengaluru', 'ty2026-27'][1] == D('31200')


def test_help_on_buybacks_follows_the_year():
    old, new = (describe(ret(p))['fields'] for p in FILING)
    assert 'whole amount you received also counts as a dividend' in old['dividends']['help']
    assert 'no longer a dividend' in new['dividends']['help'] and 'buyback' in new['stcg_111a']['help'] and 'buyback' not in old['stcg_111a']['help']


def test_form_44_needs_an_accountant_from_one_lakh_and_form_39_has_a_deadline():
    def steps(period, withheld):
        d = ret(period, entry('salary', '3000000'), entry('foreign_dividends', '600000'))
        d.guide.sources, d.guide.overseas_withholding = ['salary', 'foreign'], D(withheld)
        return ' '.join(i for s in run(d)[1]['filing_steps'] if s['id'] == 'form67' for i in s['items'])
    assert 'chartered accountant must verify' in steps('ty2026-27', '100000')
    assert 'chartered accountant' not in steps('ty2026-27', '99999') and 'chartered accountant' not in steps('ay2026-27', '150000')


@pytest.mark.parametrize('pack,bought,sold', [(AY, date(2024, 5, 1), date(2025, 6, 1)), (TY, date(2025, 5, 1), date(2026, 6, 1))])
def test_listed_etf_is_long_term_after_12_months(pack, bought, sold):
    gold = dict(asset='other_fund', description='Gold ETF', bought=bought, sold=sold, sale_value=D('150000'), cost=D('100000'))
    assert evaluate(Sale(**gold), pack)['term'] == 'short'                               # units bought from the fund house: 24 months
    x = evaluate(Sale(**gold, listed=True), pack)
    assert x['term'] == 'long' and x['category'] == 'ltcg_other' and x['taxable'] == D('50000')
    assert evaluate(Sale(**{**gold, 'sold': bought.replace(year=bought.year + 1)}, listed=True), pack)['term'] == 'short'   # exactly 12 months


def test_exported_file_uses_the_new_names():
    d = ret('ty2026-27', entry('salary', '1500000'), entry('80c', '100000'), entry('stcg_111a', '20000'))
    r, p = run(d)
    r['plan'] = p
    wb = openpyxl.load_workbook(io.BytesIO(export_xlsx(d, r, 'new')))
    text = '\n'.join(str(c) for ws in wb for row in ws.iter_rows(values_only=True) for c in row if c is not None)
    assert '156' in text and '196' in text and not re.search(r'(?<!old )\b87A\b', text)


def test_people_are_told_what_changed():
    titles = [c['title'] for c in info('ty2026-27')['changes']]
    assert len(titles) == len(CHANGES_2025) and 'Share buybacks' in titles and 'changes' not in info('ay2026-27')
    r, _ = run(ret('ty2026-27', entry('salary', '900000')))
    assert any('101 of 103 tax rules' in c and 'ITR forms' in c for c in r['cautions'])


def test_new_returns_start_with_the_year_that_can_still_be_filed():
    assert suggested(date(2026, 12, 31)) == 'ay2026-27' and suggested(date(2027, 1, 1)) == 'ty2026-27'
