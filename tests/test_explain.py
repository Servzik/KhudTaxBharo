"""The "?" beside each line of the calculation: plain words, and sums that really add up."""
import json
import random
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

from api.rules import load_pack
from engine.compute import compute
from test_fuzz_returns import make

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'ui' / 'explain.js'
pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
JARGON = re.compile(r'[{}]|_|\bFTC\b|VDA|UNVERIFIED|crosswalk|inter-head|undefined|\bNaN\b|\bnull\b|\[object')


@pytest.fixture(scope='module')
def explained(tmp_path_factory):
    """Every line of many random returns, as the window would show it."""
    rng, cases = random.Random(516), []
    for period, today in (('ay2026-27', date(2026, 11, 20)), ('ty2026-27', date(2026, 12, 20))):
        pack = load_pack(period)
        for _ in range(130):
            d = make(rng)
            d.profile.period = period
            r = compute(d, pack, today)
            cases.append({'profile': json.loads(d.profile.model_dump_json()), 'regimes': {k: r['regimes'][k] for k in ('new', 'old')}})
    data = tmp_path_factory.mktemp('explain') / 'cases.json'
    data.write_text(json.dumps(cases, default=str), encoding='utf-8')
    code = f"""const fs=require('fs'),esc=x=>String(x??''),inr=x=>'₹'+new Intl.NumberFormat('en-IN',{{maximumFractionDigits:0}}).format(Number(x)),fmtDate=x=>x;
{SCRIPT.read_text(encoding='utf-8').replace("showWhy = ", "globalThis.showWhy = ")}
const out=[];for(const c of JSON.parse(fs.readFileSync({json.dumps(str(data))},'utf8')))for(const regime of ['new','old'])for(const line of c.regimes[regime].trace){{
 const e=explainLine(line.id,regime,c,c.profile);out.push({{id:line.id,regime,period:c.profile.period,amount:Number(line.amount),...e}});}}
fs.writeFileSync({json.dumps(str(data) + '.out')},JSON.stringify(out));"""
    script = data.with_suffix('.js')
    script.write_text(code, encoding='utf-8')
    subprocess.run(['node', str(script)], check=True, capture_output=True, text=True, encoding='utf-8', timeout=60)
    return json.loads(Path(str(data) + '.out').read_text(encoding='utf-8'))


def test_every_line_has_its_own_plain_explanation(explained):
    labels = set(re.findall(r"line\('(\w+)'", (ROOT / 'engine' / 'compute.py').read_text(encoding='utf-8')))
    missing = {i for i in labels if f'\n    {i}: {{' not in SCRIPT.read_text(encoding='utf-8')}
    assert not missing
    assert all(e['name'] and len(e['what']) > 25 for e in explained)


def test_the_sums_add_up(explained):
    checked = set()
    for e in explained:
        if e['facts'] or not e['rows']:
            continue
        total = sum(v for _, v in e['rows'])
        if e['amount'] == 0 and total < 0:
            assert any('below zero' in n for n in e['notes']), e      # says why it stops at nothing
            continue
        assert abs(total - e['amount']) <= 1, e
        assert all(abs(v) <= 6 for label, v in e['rows'] if label.startswith('Rounded')), e      # a rounding row must not hide a mistake
        checked.add(e['id'])
    assert {'salary', 'business', 'house_property', 'other_sources', 'capital_gains', 'deductions', 'total_income', 'normal_tax', 'special_tax', 'annual_tax',
            'payments', 'interest_234c', 'balance'} <= checked


def test_no_developer_words(explained):
    for e in explained:
        shown = ' '.join([e['name'], e['what'], *e['notes'], *(f'{a} {b}' for a, b in e['rows']), *(x['text'] for x in e['law'])])
        assert not JARGON.search(shown), (e['id'], JARGON.search(shown)[0], shown)


def test_the_law_is_named_for_the_year(explained):
    def law(line, period):
        return next(x['text'] for e in explained if e['id'] == line and e['period'] == period for x in e['law'])
    assert law('total_income', 'ay2026-27') == 'Section 288A of the Income-tax Act, 1961'
    assert law('total_income', 'ty2026-27') == 'Section 516 of the Income-tax Act, 2025 (old 288A)'
    assert law('interest_234c', 'ay2026-27') == 'Sections 211 and 234C of the Income-tax Act, 1961'


def test_no_two_scripts_use_the_same_name():
    """The scripts share one page. A second function with a used name silently replaces the first: once, that emptied every text in the app."""
    page = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
    used = {}
    for path in [*(ROOT / 'ui' / f for f in re.findall(r'src="/static/(\w+\.js)"', page)), ROOT / 'web' / 'online.js', ROOT / 'web' / 'boot.js']:
        for name in re.findall(r'^(?:async )?(?:function\*? |const |let |class )(\w+)', path.read_text(encoding='utf-8'), re.M):
            assert name not in used, f'{name} is in both {used[name]} and {path.name}'
            used[name] = path.name
    assert len(used) > 100
