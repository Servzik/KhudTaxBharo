"""Results read from the Income Tax Department's own online calculator.

These are independent of this app: amounts were typed into the official
calculator and its output recorded in tests/golden/<period>/official_calculator.json.
"""
import json
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest

from api.rules import load_pack
from conftest import case
from engine.compute import compute
from engine.period import info
from engine.planner import _inr, statement

CASES = [(p.parent.name, doc, c) for p in sorted((Path(__file__).parent / 'golden').glob('*/official_calculator.json'))
         for doc in [json.loads(p.read_text(encoding='utf-8'))] for c in doc['cases']]
LINE = {'normal_tax': 'normal_tax', 'special_tax': 'special_tax', 'rebate': 'rebate', 'cess': 'cess', 'surcharge': 'surcharge', 'interest_234a': 'interest_234a',
        'interest_234b': 'interest_234b', 'interest_234c': 'interest_234c', 'fees': 'fees', 'balance': 'balance'}


@pytest.mark.parametrize('period,doc,c', CASES, ids=lambda x: x['id'] if isinstance(x, dict) and 'id' in x else (x if isinstance(x, str) else ''))
def test_matches_official_calculator(period, doc, c):
    year = info(period)
    filing = date.fromisoformat(c['filing_date']) if 'filing_date' in c else date(year['fy1'], 7, 31)
    kind = 'belated' if 'filing_date' in c else 'original'
    data = case(c.get('income') or {'other_income': c['taxable']}, period=period, age=c['age'], filing_date=filing, return_kind=kind)
    result = compute(data, load_pack(period), filing)
    assert result['regimes']['new']['annual_tax'] == D(c['new'])
    if 'old' in c:
        assert result['regimes']['old']['annual_tax'] == D(c['old'])
    lines = {l['id']: l['amount'] for l in result['regimes']['new']['trace']}
    for key, value in c.get('detail', {}).items():
        assert lines[LINE[key]] == D(value), key


@pytest.mark.parametrize('period', ['ay2026-27', 'ty2026-27'])
def test_rebate_limit_counts_gains_and_the_difference_is_explained(period):
    doc = json.loads((Path(__file__).parent / 'golden' / period / 'official_calculator.json').read_text(encoding='utf-8'))
    pack, filing = load_pack(period), date(info(period)['fy1'], 7, 31)
    for c in doc['rebate_limit_differs']['cases']:
        data = case(c['income'], period=period, filing_date=filing)
        result = compute(data, pack, filing)
        assert result['regimes']['new']['annual_tax'] == D(c['app'])
        note = [r for r in statement(data, result, pack, 'new') if r['label'].startswith('Why the')]
        gap = int(c['app']) - int(c['calculator'])
        assert len(note) == 1 and note[0]['amount'] is None and _inr(gap) in note[0]['note']
    for plain in ({'other_income': '1300000'}, {'other_income': '1210000'}, {'other_income': '900000', 'stcg_111a': '100000'}, {'other_income': '3000000', 'ltcg_other': '100000'}):
        data = case(plain, period=period, filing_date=filing)
        assert not any(r['label'].startswith('Why the') for r in statement(data, compute(data, pack, filing), pack, 'new'))
