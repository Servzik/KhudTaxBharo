"""The tax beside a question must follow the box. A figure left over from an earlier amount looks like an answer, and is wrong.

Found by a person who added zeros to 12,00,000: the box held 12,00,0000 on the way to 1.2 crore, the engine refused the comma, and
the page kept the old tax without a word.
"""
import json
import shutil
import subprocess
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from engine.amounts import LIMIT, parse_amount

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
SCRIPTS = ('app.js', 'guided.js', 'scenes.js', 'support.js', 'explain.js', 'motion.js', 'screens.js')
PAGE = """
const fs = require('fs'), vm = require('vm');
const nothing = new Proxy(function () {}, { get: (_, k) => k === Symbol.toPrimitive ? () => '' : nothing, apply: () => nothing, construct: () => nothing, set: () => true });
const page = vm.createContext({ document: nothing, location: { search: '', href: '', pathname: '/' }, navigator: { userAgent: '' }, localStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  MutationObserver: class { observe() {} }, Node: {}, NodeFilter: {}, Event: class {}, URL, URLSearchParams, Intl, structuredClone, console, performance, fetch: () => new Promise(() => {}),
  setTimeout, clearTimeout, setInterval: () => 0, clearInterval() {}, requestAnimationFrame: () => 0, addEventListener() {}, matchMedia: () => nothing, scrollTo() {} });
page.window = page.globalThis = page;
for (const name of SCRIPTS) vm.runInContext(fs.readFileSync(ROOT + '/ui/' + name, 'utf8'), page, { filename: name });
"""


def in_the_page(code, tmp_path):
    """Run code with the app's own scripts loaded. It answers by calling done(value)."""
    script = tmp_path / 'page.js'
    script.write_text(f'const ROOT = {json.dumps(ROOT.as_posix())}, SCRIPTS = {json.dumps(SCRIPTS)};{PAGE}page.done = v => {{ process.stdout.write(JSON.stringify(v)); process.exit(0); }};\n'
                      f'vm.runInContext({json.dumps(code)}, page);', encoding='utf-8')
    run = subprocess.run(['node', str(script)], capture_output=True, text=True, encoding='utf-8', timeout=30)
    assert run.returncode == 0, run.stderr[-1500:]
    return json.loads(run.stdout)


def typed(start, keys):
    """Every text the box holds on the way: a character adds to the end, < deletes the last one."""
    text, out = start, []
    for key in keys:
        text = text[:-1] if key == '<' else text + key
        out.append(text)
    return out


JOURNEYS = {
    'zeros added to 12 lakh': typed('12,00,000', '0' * 7), 'zeros taken off again': typed('1,20,00,00,00,000', '<' * 9),
    'typed from nothing': typed('', '12000000000'), 'with commas as typed': typed('', '1,20,00,000'), 'in crore': ['1.2 cr', '120 cr', '12000 cr', '1,20,000 cr', '12 lakh'],
    'a monthly sum': ['1,00,0000 x 12', '12,00,0000 + 5,000'], 'paise': ['12,00,0000.5', '1200000.55', '12,00,000.'],
}


@pytest.mark.parametrize('journey', JOURNEYS)
def test_the_engine_accepts_every_amount_the_page_understands(journey, tmp_path):
    texts = JOURNEYS[journey]
    sent = in_the_page(f'done({json.dumps(texts)}.map(t => [plainAmount(t), uiAmount(t)]))', tmp_path)
    for text, (plain, understood) in zip(texts, sent):
        assert understood is not None, f'{text!r} was not understood'
        assert parse_amount(plain) == Decimal(str(understood)), text


def test_the_page_and_the_engine_have_the_same_limit(tmp_path):
    assert in_the_page('done(AMOUNT_LIMIT)', tmp_path) == int(LIMIT)


def test_what_cannot_be_read_is_sent_as_it_is(tmp_path):
    """So that the engine can say what is wrong with it."""
    assert in_the_page("done(['', '  ', '1.2 c', 'abc', '1e9'].map(plainAmount))", tmp_path) == ['', '', '1.2 c', 'abc', '1e9']


def salary_tax(salary):
    """The new regime on a salary alone, written out separately from the engine: slabs, rebate, surcharge, both reliefs and cess."""
    income = max(Decimal(0), Decimal(salary) - 75_000)
    income = (income / 10).quantize(Decimal(1), rounding='ROUND_HALF_UP') * 10

    def slabs(x):
        return sum((min(x, Decimal(top)) - low) * rate / 100 for low, top, rate in ((400_000, 800_000, 5), (800_000, 1_200_000, 10), (1_200_000, 1_600_000, 15), (1_600_000, 2_000_000, 20),
                                                                          (2_000_000, 2_400_000, 25), (2_400_000, Decimal('Infinity'), 30)) if x > low)
    tax = slabs(income)
    if income <= 1_200_000:
        return Decimal(0)
    tax = min(tax, income - 1_200_000) if tax > income - 1_200_000 else tax
    steps = ((5_000_000, 10), (10_000_000, 15), (20_000_000, 25))
    rate = max((r for over, r in steps if income > over), default=0)
    if rate:
        over, before = max((o, next((r for p, r in reversed(steps) if p < o), 0)) for o, _ in steps if income > o)
        most = slabs(Decimal(over)) * (100 + before) / 100 + income - over
        tax = min(tax * (100 + rate) / 100, most)
    return tax * Decimal('1.04')


@pytest.fixture(scope='module')
def client(tmp_path_factory):
    with TestClient(create_app(tmp_path_factory.mktemp('live') / 'none.vault'), base_url='http://127.0.0.1') as c:
        c.headers['X-ITR-Token'] = c.get('/api/session').json()['token']
        yield c


@pytest.mark.parametrize('period', ['ay2026-27', 'ty2026-27'])
def test_the_tax_is_right_from_nothing_to_the_largest_amount(client, period):
    amounts = ['0', '1', '475000', '1200000', '1275000', '1275010', '1300000', '1345000', '2475000', '5074990', '5075000', '5075010', '5200000', '10074990', '10075010', '10300000', '12000000', '20075010', '20500000',
               '1200000000', '120000000000', '1200000000000', str(LIMIT)]
    for amount in amounts:
        reply = client.post('/api/preview', json={'profile': {'id': 'draft', 'period': period, 'residency': 'ROR', 'residency_confirmed': True, 'business_mode': 'none', 'foreign_assets': False, 'income_types': []},
                                                  'entries': [{'category': 'salary', 'amount': amount, 'evidence': {'confirmed': True}}]})
        assert reply.status_code == 200, (amount, reply.text)
        tax = Decimal(str(reply.json()['result']['regimes']['new']['annual_tax']))
        assert abs(tax - salary_tax(amount)) <= 10, (amount, tax, salary_tax(amount))


LIVE = """
  const note = { textContent: 'usual note', dataset: {} }, marks = new Set();
  const slip = { classList: { add: c => marks.add(c), remove: c => marks.delete(c), contains: c => marks.has(c) }, querySelectorAll: () => [note], isConnected: true };
  const seen = [];
"""


def test_a_slow_engine_ends_on_the_last_amount_without_falling_behind(tmp_path):
    """On a slow phone each sum takes longer than the typing. Only the newest text may be worked out next."""
    asked, shown = in_the_page("""
      let box = '', shown = []; const asked = [];
      const work = oneAtATime(async () => { const text = box; asked.push(text); await new Promise(r => setTimeout(r, 400)); shown.push(text); });
      (async () => { for (const text of ['1', '12', '120', '1200', '12000']) { box = text; work(); await new Promise(r => setTimeout(r, 8)); } await new Promise(r => setTimeout(r, 1000)); done([asked, shown]); })();
    """, tmp_path)
    assert shown[-1] == '12000' and asked == ['1', '12000']


def test_a_refused_amount_never_leaves_the_old_tax_looking_right(tmp_path):
    during, after = in_the_page(LIVE + """
      figuresWait(slip, 'That amount is too large.');
      const during = [[...marks], note.textContent];
      figuresWait(slip, 'Type a number.');
      figuresReady(slip);
      done([during, [[...marks], note.textContent]]);
    """, tmp_path)
    assert during == [['waiting'], 'That amount is too large.']
    assert after == [[], 'usual note']


def test_one_failed_sum_does_not_stop_the_next(tmp_path):
    assert in_the_page("""
      let n = 0; const work = oneAtATime(async () => { n++; if (n === 1) throw Error('refused'); });
      (async () => { await work().catch(() => {}); await work(); done(n); })();
    """, tmp_path) == 2


def test_an_answer_to_an_earlier_amount_is_not_shown():
    """On a slow phone the box can change while the sum is being done. Both places that show a tax compare the box with what they asked."""
    screens = (ROOT / 'ui' / 'screens.js').read_text(encoding='utf-8')
    slip = screens[screens.index('function bindLive()'):screens.index('function welcomeView()')]
    home = screens[screens.index('function bindWelcome()'):]
    assert slip.index('JSON.stringify(questionBody(form)) !== asked') < slip.index('side.innerHTML = slipView(payload)')
    assert home.index('uiAmount(box.value) !== v') < home.index('out.innerHTML = quickOut(p)')
