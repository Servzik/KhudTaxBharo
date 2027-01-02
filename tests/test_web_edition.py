"""Online edition: the in-page bridge answers like the server, and the built page keeps its promises."""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# The bridge replaces thread helpers for the whole process, so it runs in its own Python.
SCRIPT = r"""
import asyncio, json, sys
from pathlib import Path
sys.path[:0] = [sys.argv[1], sys.argv[1] + '/web']
source = Path(sys.argv[1], 'web', 'bridge.py').read_text(encoding='utf-8').replace("'/vault/local.vault'", repr(sys.argv[2]))
import types
bridge = types.ModuleType('bridge'); exec(compile(source, 'bridge.py', 'exec'), bridge.__dict__)

async def main():
    out = {}
    await bridge.start()
    async def call(method, path, body=None, raw=None, **headers):
        data = raw if raw is not None else b'' if body is None else json.dumps(body).encode()
        h = [(k.replace('_', '-'), v) for k, v in headers.items()] + [('X-ITR-Token', out.get('token', ''))]
        if body is not None: h.append(('Content-Type', 'application/json'))
        path, _, query = path.partition('?')
        status, response_headers, content = await bridge.handle(method, path, query, h, data)
        return status, dict(response_headers), content
    s = json.loads((await call('GET', '/api/session'))[2]); out['token'] = s['token']; out['exists_first'] = s['exists']
    out['no_change'] = bridge.vault_change() is None
    out['create'] = (await call('POST', '/api/unlock', {'passphrase': 'made-up-pass-1', 'create': True}))[0]
    first, again = bridge.vault_change(), bridge.vault_change()
    out['change_new_then_retry'] = [first[1], again[1]]; out['encrypted'] = first[0].startswith(b'ITR-LOCAL-VAULT-v1')
    bridge.vault_saved(); out['saved'] = bridge.vault_change() is None
    r = await call('POST', '/api/returns', {'name': 'Made Up Name'}); out['return'] = r[0]
    changed = bridge.vault_change(); out['name_hidden'] = b'Made Up Name' not in changed[0]
    example = await call('GET', '/api/examples/form16-sample.pdf'); out['example'] = [example[0], example[2][:4].decode()]
    read = await call('POST', '/api/documents/extract', raw=example[2], X_File_Name='form16.pdf', X_PDF_Password='')
    out['form16'] = {f['key']: f['value'] for f in json.loads(read[2])['fields']}.get('salary')
    scan = Path(sys.argv[1], 'tests', 'fixtures', 'form16-scanned.pdf').read_bytes()
    scanned = await call('POST', '/api/documents/extract', raw=scan, X_File_Name='scan.pdf', X_PDF_Password='')
    out['scan'] = [scanned[0], json.loads(scanned[2])['detail']]
    out['rules_update'] = (await call('POST', '/api/rules-update/apply', {}))[0]
    out['wrong_token'] = (await bridge.handle('GET', '/api/returns', '', [], b''))[0]
    out['wipe'] = (await call('POST', '/api/wipe', {'confirmation': 'WIPE VAULT'}))[0]
    out['deleted'] = bridge.vault_change()[0] == b''
    print(json.dumps(out))
asyncio.run(main())
"""


def test_bridge_answers_requests_and_reports_vault_changes(tmp_path):
    run = subprocess.run([sys.executable, '-c', SCRIPT, str(ROOT), (tmp_path / 'local.vault').as_posix()], capture_output=True, text=True, encoding='utf-8', cwd=ROOT)
    assert run.returncode == 0, run.stderr[-2000:]
    out = json.loads(run.stdout.strip().splitlines()[-1])
    assert out['exists_first'] is False and out['no_change'] and out['create'] == 200
    assert out['change_new_then_retry'] == [True, False]      # a retried save must not fail an unrelated request
    assert out['encrypted'] and out['saved'] and out['return'] == 200 and out['name_hidden']
    assert out['example'] == [200, '%PDF'] and out['form16'] == '1800000.00'
    assert out['scan'][0] == 422 and 'desktop version' in out['scan'][1]
    assert out['rules_update'] == 409 and out['wrong_token'] == 403
    assert out['wipe'] == 200 and out['deleted']


@pytest.fixture(scope='module')
def site(tmp_path_factory):
    from tools.build_web import build
    out = tmp_path_factory.mktemp('site') / 'web'
    build(out, with_runtime=False)
    return out


def test_page_can_only_connect_to_its_own_site(site):
    page = (site / 'index.html').read_text(encoding='utf-8')
    policy = re.search(r'Content-Security-Policy" content="([^"]+)"', page)[1]
    rules = dict(x.strip().split(' ', 1) for x in policy.split(';'))
    assert rules['default-src'] == "'none'" and rules['connect-src'] == "'self'" and rules['img-src'] == "'self' data:"
    assert "'unsafe-eval'" not in policy and 'http' not in policy and '*' not in policy
    assert page.index('Content-Security-Policy') < page.index('<script')
    assert not re.search(r'(?:src|href)="(?:https?:)?//', page)             # nothing loaded from another site


def test_a_shared_link_shows_the_cover(site):
    """WhatsApp, X and LinkedIn read these tags from the page itself; they need full addresses and a picture that is not too heavy."""
    from PIL import Image
    page = (site / 'index.html').read_text(encoding='utf-8')
    tag = lambda name: re.search(rf'<meta (?:property|name)="{name}" content="([^"]+)">', page)[1]
    assert tag('og:image') == tag('twitter:image') == 'https://khudtaxbharo.github.io/cover.jpg'
    assert tag('og:url') == 'https://khudtaxbharo.github.io/' and tag('twitter:card') == 'summary_large_image'
    assert (tag('og:image:width'), tag('og:image:height')) == ('1280', '640') and tag('og:image:alt')
    assert Image.open(site / 'cover.jpg').size == (1280, 640) and (site / 'cover.jpg').stat().st_size < 300_000
    assert tag('description') == tag('og:description') and 'worksheet' not in tag('description')
    assert tag('og:title') == re.search('<title>([^<]+)</title>', page)[1]


def words(page):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>', ' ', page[page.index('<body'):], flags=re.S)))


def test_search_engines_can_read_what_the_app_does(site):
    """Most crawlers never run the tax engine, so the page says it in plain HTML before the app starts."""
    page = (site / 'index.html').read_text(encoding='utf-8')
    text = words(page)
    assert len(text.split()) > 120
    assert all(x in text for x in ('income-tax return', 'Form 16', 'F&amp;O', 'crypto', 'ITR-3', 'Free'))
    facts = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)[1])
    assert facts['@type'] == 'SoftwareApplication' and facts['offers']['price'] == '0' and 'aggregateRating' not in facts      # no made-up ratings
    for g in (site / 'guides').glob('*.html'):
        assert f'guides/{g.name}' in page


def test_guides_are_complete_and_follow_the_rules(site):
    guides = sorted((site / 'guides').glob('*.html'))
    assert len(guides) == len(list((ROOT / 'web' / 'guides').glob('*.html'))) >= 6
    sitemap = (site / 'sitemap.xml').read_text(encoding='utf-8')
    for g in guides:
        page = g.read_text(encoding='utf-8')
        assert '{{' not in page and '<script' not in page, g.name
        assert re.search(r'<title>[^<]{20,70}</title>', page) and re.search(r'name="description" content="[^"]{60,200}"', page), g.name
        assert page.count('<h1') == 1 and 'not a tax adviser' in page and 150 < len(words(page).split()) < 600, g.name
        assert f'https://khudtaxbharo.github.io/guides/{g.name}' in sitemap
        for link in re.findall(r'href="([^"#:]+?)(?:\?[^"]*)?"', page):
            assert (g.parent / link).resolve().exists(), (g.name, link)
    revise = (site / 'guides' / 'revise-itr.html').read_text(encoding='utf-8')
    assert '31 March 2027' in revise and '₹1,000' in revise and '₹5,00,000' in revise      # filled in from the approved rules


def test_search_engines_find_the_site_map(site):
    assert 'Sitemap: https://khudtaxbharo.github.io/sitemap.xml' in (site / 'robots.txt').read_text(encoding='utf-8')


def test_ai_tools_get_a_plain_summary(site):
    text = (site / 'llms.txt').read_text(encoding='utf-8')
    assert text.startswith('# KhudTaxBharo') and 'not a tax adviser' in text and 'guides/revise-itr.html' in text


def test_links_work_in_a_sub_folder(site):
    for f in [site / 'index.html', *(f for f in (site / 'static').iterdir() if f.suffix != '.png')]:
        text = f.read_text(encoding='utf-8')
        assert '/static/' not in text and 'href="/"' not in text, f.name
    order = re.findall(r'src="static/(\w+)\.js', (site / 'index.html').read_text(encoding='utf-8'))
    assert order == ['boot', 'app', 'guided', 'scenes', 'support', 'explain', 'motion', 'screens', 'online']


def test_bundle_has_the_rules_and_nothing_private(site):
    from api.rules import load_pack
    names = zipfile.ZipFile(site / 'app.zip').namelist()
    assert 'bridge.py' in names and 'engine/compute.py' in names and 'rules/ita1961/ay2026-27/manifest.json' in names
    assert not [n for n in names if n.startswith(('data/', 'tests/', 'backups/')) or n.endswith('.vault') or '_backups' in n or '_history' in n]
    for n in names:
        if n.startswith('rules/'):
            assert zipfile.ZipFile(site / 'app.zip').read(n) == (ROOT / n).read_bytes()     # approval depends on exact bytes
    assert load_pack('ay2026-27')['manifest']['status'] == 'verified'


def test_every_runtime_file_has_a_fingerprint():
    lock = json.loads((ROOT / 'web' / 'runtime.lock.json').read_text(encoding='utf-8'))
    assert all(re.fullmatch('[0-9a-f]{64}', f['sha256']) and f['url'].startswith('https://') for f in lock['files'])
    files = {f['file'] for f in lock['files']}
    assert {p['file_name'] for p in lock['lock']['packages'].values()} <= files
    plain = lambda names: {n.lower().replace('_', '-') for n in names}
    assert plain(d for p in lock['lock']['packages'].values() for d in p['depends']) <= plain(lock['lock']['packages'])


def test_builder_finds_the_rules_when_run_on_its_own(tmp_path):
    """GitHub runs the builder as a program, where the project folder is not on the path by itself."""
    code = f"import runpy; print(runpy.run_path({str(ROOT / 'tools' / 'build_web.py')!r})['fact']('ay2026-27', 'revised_end'))"
    done = subprocess.run([sys.executable, '-c', code], cwd=tmp_path, capture_output=True, text=True, encoding='utf-8')
    assert done.stdout.strip() == '31 March 2027', done.stderr[-300:]


def test_returns_saved_under_the_old_name_still_open(site):
    """The app was called TaxoraX until 1.2.0. These names are inside people's browsers and files, so they never change."""
    from api.vault import MAGIC
    assert MAGIC == b'ITR-LOCAL-VAULT-v1\n'
    assert "indexedDB.open('taxorax', 1)" in (site / 'static' / 'engine.js').read_text(encoding='utf-8')
    for name, script in (('taxorax-backup', 'online.js'), ('taxorax-vault', 'boot.js'), ('taxorax-filed', 'screens.js'), ('taxorax-support', 'guided.js')):
        assert f"'{name}'" in (site / 'static' / script).read_text(encoding='utf-8')


def test_the_shared_stamp_has_a_clear_background():
    from PIL import Image
    stamp = Image.open(ROOT / 'ui' / 'filed-stamp.png').convert('RGBA')
    w, h = stamp.size
    assert {stamp.getpixel(p)[3] for p in ((0, 0), (w-1, 0), (0, h-1), (w-1, h-1), (w//2, 1), (1, h//2))} == {0}      # no grey box in a chat
    assert stamp.getpixel((w//2, h//2))[3] == 255


def test_the_stamp_makes_no_official_claim():
    """It must never look like a government stamp, or like proof of filing."""
    drawing = (ROOT / 'tools' / 'make_brand.py').read_text(encoding='utf-8').split('IDS = count(1)')[1]
    assert not re.search(r'caps\("[^"]*(INDIA|REVENUE|BHARAT|GOVT)', drawing)
    card = (ROOT / 'ui' / 'screens.js').read_text(encoding='utf-8')
    assert 'your proof of filing is the acknowledgement (ITR-V) from the portal' in card



def test_every_library_is_in_exactly_one_part():
    """engine.js downloads the libraries in parts. One that is in no part would be missing only when somebody needs it."""
    from tools.build_web import LOCK, UNUSED, norm
    parts = {k: re.findall(r"'([^']+)'", v) for k, v in re.findall(r'^  (\w+): \[(.*?)\],$', (ROOT / 'web' / 'engine.js').read_text(encoding='utf-8'), re.M)}
    assert list(parts) == ['start', 'save', 'read', 'write']
    packages, covered = {norm(k): [norm(d) for d in p['depends']] for k, p in json.loads(LOCK.read_text(encoding='utf-8'))['lock']['packages'].items()}, set()
    def add(name):
        if name not in covered and name not in UNUSED:
            covered.add(name)
            for d in packages[name]:
                add(d)
    for names in parts.values():
        assert not covered & set(names)
        for name in names:
            add(name)
    assert covered == set(packages) - UNUSED


def test_the_pdf_reader_works_without_the_tables_it_leaves_out(tmp_path):
    """The online edition drops the Chinese, Japanese and Korean tables. Form 16, AIS and the notice must still read the same."""
    import zipfile as z, pdfminer
    from tools.build_web import without_cjk
    folder = Path(pdfminer.__file__).parent
    with z.ZipFile(tmp_path / 'full.whl', 'w') as w:
        for f in folder.rglob('*'):
            if f.is_file() and '__pycache__' not in f.parts:
                w.write(f, 'pdfminer/' + f.relative_to(folder).as_posix())
    small = tmp_path / 'small.whl'
    small.write_bytes(without_cjk((tmp_path / 'full.whl').read_bytes()))
    assert small.stat().st_size < 400_000 < (tmp_path / 'full.whl').stat().st_size
    read = "import sys; sys.path[:0]=[sys.argv[1], *sys.argv[2].split('|')]; import pdfplumber, pdfminer, io; from pathlib import Path; assert 'small' not in sys.argv[1] or 'small' in pdfminer.__file__; exec(chr(10).join(['def text(f):','  try: return [p.extract_text() for p in pdfplumber.open(f).pages]','  except Exception as e: return type(e).__name__'])); print([(f.name, text(f)) for d in sys.argv[3:] for f in sorted(Path(d).rglob('*.pdf'))])"
    full, trimmed = (subprocess.run([sys.executable, '-c', read, first, '', str(ROOT / 'examples'), str(ROOT / 'tests' / 'fixtures')], capture_output=True, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONIOENCODING': 'utf-8'}, timeout=90) for first in (str(ROOT), str(small)))
    assert full.returncode == trimmed.returncode == 0, trimmed.stderr[-600:]
    assert full.stdout == trimmed.stdout and len(full.stdout) > 2000


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
def test_the_home_page_is_there_before_the_engine(site):
    page = (site / 'index.html').read_text(encoding='utf-8')
    app = page[page.index('<div id="app"'):page.index('<template id="home-returning">')]
    assert 'Do your own income-tax return' in app and 'data-guide="start"' in app and 'id="quick-salary"' in app
    assert '₹97,500' in app and 'Free, with no account. Your figures stay in this browser.' in app      # worked out by the real engine when the site is built
    assert 'undefined' not in app and '[object' not in app and 'NaN' not in app and 'days left' not in app
    assert 'Open my returns' in page[page.index('<template id="home-returning">'):page.index('</template>')]
    assert 'token' not in app.lower() and re.search(r'data-until="\d{4}-\d\d-\d\d"', app)
    assert len(page) < 40_000


def test_a_lost_script_is_noticed(site):
    """One script that never arrived left a page that looked ready and did nothing."""
    boot = (site / 'static' / 'boot.js').read_text(encoding='utf-8')
    page = (site / 'index.html').read_text(encoding='utf-8')
    assert re.search(r"addEventListener\('error', event => \{ if \(event\.target\?\.tagName === 'SCRIPT'\) lost\(\); \}, true\)", boot)
    assert re.findall(r'<script src="static/(\w+)\.js', page)[0] == 'boot'      # it must run before the others to see them fail
    last = re.findall(r'<script src="static/(\w+)\.js', page)[-1]
    assert last == 'online' and 'if (!window.KHUDTAXBHARO_ONLINE) {' in (site / 'static' / 'online.js').read_text(encoding='utf-8')      # and when boot itself is the lost one


LIGHT_START = r"""
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
class Later:      # as in the browser, where these arrive a little after the page
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in {'pdfplumber', 'pdfminer', 'openpyxl', 'reportlab', 'xlrd', 'msoffcrypto', 'olefile', 'PIL', 'cryptography', 'charset_normalizer'}: raise ModuleNotFoundError('not here yet: ' + name)
sys.meta_path.insert(0, Later())
from fastapi.testclient import TestClient
from api.app import create_app
c = TestClient(create_app(Path(sys.argv[2])), base_url='http://127.0.0.1')
s = c.get('/api/session').json(); c.headers['X-ITR-Token'] = s['token']
body = {'profile': {'id': 'draft', 'period': s['suggested']}, 'entries': [{'category': 'salary', 'amount': '1500000', 'evidence': {'confirmed': True}}]}
first = c.post('/api/preview', json=body)
out = {'returns': c.get('/api/returns').status_code, 'demo': c.get('/api/returns/demo-simple').status_code, 'preview': first.status_code, 'tax': first.json()['result']['regimes']['new']['annual_tax'],
       'guided': c.post('/api/guided/apply', json={'data': first.json()['data'], 'step': 'salary', 'values': {'salary': '1800000'}}).status_code, 'rules': c.get('/api/rules/' + s['suggested']).status_code}
print(json.dumps(out))
"""


def test_the_first_minute_needs_none_of_the_heavy_parts(tmp_path):
    """The online edition downloads the document readers, the PDF writer and the encryption after the page is in use."""
    done = subprocess.run([sys.executable, '-c', LIGHT_START, str(ROOT), str(tmp_path / 'local.vault')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    assert done.returncode == 0, done.stderr[-800:]
    out = json.loads(done.stdout.strip().splitlines()[-1])
    assert out.pop('tax') == '97500' and out.pop('returns') == 423 and set(out.values()) == {200}, out      # 423: nothing is unlocked yet
