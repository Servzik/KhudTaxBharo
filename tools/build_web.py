"""Build the online edition: the same app, running entirely inside the visitor's browser.

    python tools/build_web.py                 build into build/web/
    python tools/build_web.py --serve 8777    build, then serve it locally
    python tools/build_web.py --update-lock   refresh web/runtime.lock.json after changing a version

The output is plain files for any static host, such as GitHub Pages. Python runs
in the page through Pyodide. Every runtime file is served from the same site as
the app, and must match the SHA-256 recorded in web/runtime.lock.json.
"""
import argparse
import hashlib
import io
import json
import html
from datetime import date
from decimal import Decimal
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB, OUT, CACHE = ROOT / 'web', ROOT / 'build' / 'web', ROOT / 'build' / 'web-cache'
LOCK = WEB / 'runtime.lock.json'

PYODIDE = '314.0.8'
CDN = f'https://cdn.jsdelivr.net/pyodide/v{PYODIDE}/full/'
CORE = ('pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip')
BUNDLED = ('fastapi', 'pydantic', 'pyyaml', 'cryptography', 'pillow', 'charset-normalizer', 'xlrd')   # built for the browser by Pyodide
PYPI = {'pdfplumber': '0.11.10', 'pdfminer.six': '20260107', 'openpyxl': '3.1.5', 'et-xmlfile': '2.0.0',
        'reportlab': '4.5.1', 'msoffcrypto-tool': '6.1.0', 'olefile': '0.47'}                          # pure Python

SITE = 'https://khudtaxbharo.github.io/'
# The page may talk only to its own site, so nothing on it can send a return anywhere else.
CSP = ("default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self' blob:; connect-src 'self'; "
       "style-src 'self' 'unsafe-inline'; img-src 'self' data:; base-uri 'none'; form-action 'none'")


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'KhudTaxBharo build'}), timeout=120) as r:
        return r.read()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def norm(name):
    return name.lower().replace('_', '-').replace('.', '-')


def update_lock():
    """Record the exact files and fingerprints the online edition uses."""
    full = json.loads(fetch(CDN + 'pyodide-lock.json'))
    by_name = {norm(k): (k, v) for k, v in full['packages'].items()}
    files, packages, seen = [], {}, set()

    def add(name):
        key = norm(name)
        if key in seen:
            return
        seen.add(key)
        original, p = by_name[key]
        for d in p['depends']:
            add(d)
        packages[original] = {**p, 'imports': []}
        files.append({'file': p['file_name'], 'url': CDN + p['file_name'], 'sha256': p['sha256']})

    for name in BUNDLED:
        add(name)
    for name, version in PYPI.items():
        meta = json.loads(fetch(f'https://pypi.org/pypi/{name}/{version}/json'))
        wheel = next(u for u in meta['urls'] if u['filename'].endswith('-none-any.whl'))
        digest = wheel['digests']['sha256']
        packages[norm(name)] = {'name': norm(name), 'version': version, 'file_name': wheel['filename'], 'install_dir': 'site', 'sha256': digest,
                          'package_type': 'package', 'imports': [], 'depends': [], 'unvendored_tests': False}
        files.append({'file': wheel['filename'], 'url': wheel['url'], 'sha256': digest})
    for name in CORE:
        files.append({'file': name, 'url': CDN + name, 'sha256': sha(fetch(CDN + name))})
    LOCK.write_text(json.dumps({'pyodide': PYODIDE, 'files': files, 'lock': {'info': full['info'], 'packages': packages}}, indent=1) + '\n',
                    encoding='utf-8', newline='\n')
    print(f'{LOCK.relative_to(ROOT)}: {len(files)} files, {len(packages)} packages')


UNUSED = {'httpx', 'jinja2', 'markupsafe'}      # fastapi lists them for features this app does not have


def without_cjk(wheel):
    """The PDF reader without its character tables for Chinese, Japanese and Korean: 6.4 of its 6.6 MB. A PDF that asks for one is read without it."""
    source, buffer = zipfile.ZipFile(io.BytesIO(wheel)), io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for entry in source.infolist():
            if not (entry.filename.startswith('pdfminer/cmap/') and entry.filename.endswith('.gz')):
                info = zipfile.ZipInfo(entry.filename, (2026, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, source.read(entry))
    return buffer.getvalue()


def runtime(target):
    lock = json.loads(LOCK.read_text(encoding='utf-8'))
    packages = {k: {**p, 'depends': [d for d in p['depends'] if norm(d) not in UNUSED]} for k, p in lock['lock']['packages'].items() if norm(k) not in UNUSED}
    by_file, needed = {p['file_name']: p for p in packages.values()}, {p['file_name'] for p in packages.values()} | set(CORE)
    CACHE.mkdir(parents=True, exist_ok=True)
    target.mkdir(parents=True)
    total = 0
    for f in lock['files']:
        if f['file'] not in needed:
            continue
        cached = CACHE / f"{f['sha256'][:12]}-{f['file']}"
        data = cached.read_bytes() if cached.exists() else fetch(f['url'])
        if sha(data) != f['sha256']:
            raise SystemExit(f"{f['file']} does not match its recorded fingerprint. Nothing was built.")
        if not cached.exists():
            cached.write_bytes(data)
        if f['file'].startswith('pdfminer'):
            data = without_cjk(data)
            by_file[f['file']]['sha256'] = sha(data)
        (target / f['file']).write_bytes(data)
        total += len(data)
    (target / 'pyodide-lock.json').write_text(json.dumps({**lock['lock'], 'packages': packages}), encoding='utf-8')
    return total


def app_bundle():
    """The Python code, rules and samples, in a byte-for-byte repeatable zip."""
    files = [p for folder in ('api', 'engine', 'parsers') for p in (ROOT / folder).rglob('*.py')]
    files += [p for p in (ROOT / 'rules').rglob('*') if p.is_file() and not {'_backups', '_history'} & set(p.relative_to(ROOT).parts)]
    files += [p for p in (ROOT / 'examples').iterdir() if p.is_file()]
    files += list((ROOT / 'itr_mapping').glob('*/*.yaml')) + list((ROOT / 'itr_mapping').glob('*/*.json'))
    files += [ROOT / 'cli.py']
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(files):
            info = zipfile.ZipInfo(p.relative_to(ROOT).as_posix(), (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
        z.writestr(zipfile.ZipInfo('bridge.py', (2026, 1, 1, 0, 0, 0)), (WEB / 'bridge.py').read_bytes())
    return buffer.getvalue()


def replace(text, old, new, count=1):
    if text.count(old) != count:
        raise SystemExit(f'Expected {count} of {old!r}, found {text.count(old)}. Update tools/build_web.py.')
    return text.replace(old, new)


# Read by search engines and AI tools, which do not run the app. It stays at the end of the home page.
LOADING = '<p id="boot-text">Getting the tax engine ready…</p><div class="boot-bar"><i></i></div><p class="boot-note">It downloads once, on the first visit. Then it carries on by itself.</p>'
INTRO = """<details class="boot-intro quiet-details"><summary>More about KhudTaxBharo, and short tax guides</summary><h2>Do your own Indian income-tax return, free</h2>
<p>KhudTaxBharo is a free, open-source app for filing your own Indian income-tax return (ITR). Answer plain questions and see the tax you owe or get back, line by line. Then copy each figure to the Income Tax portal, in the order it asks.</p>
<ul><li><strong>Private:</strong> no account, no ads and no tracking. Your papers are read on your own device.</li>
<li><strong>Reads your papers:</strong> Form 16, AIS, and tax reports from Groww, Zerodha, INDmoney, Lemonn, CoinSwitch or any other broker.</li>
<li><strong>Covers most people:</strong> salary, freelance work (44ADA), small business (44AD), rent, shares, mutual funds, F&amp;O, intraday, crypto, US shares and NRI income, in ITR-1, ITR-2, ITR-3 and ITR-4.</li>
<li><strong>Old or new regime:</strong> it compares both for your own figures.</li>
<li><strong>Tax notices:</strong> open a 143(1) notice to see what changed, why, and what to do next.</li></ul>
<p>It runs in the browser, and there are downloads for Windows, Mac and Linux. KhudTaxBharo is a helper, not a tax adviser, and it is not connected to the Income Tax Department. All its code is open on GitHub.</p>"""


def fact(period, key):
    """A value from the approved rules, written for a sentence, so a guide can never disagree with the app."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from api.rules import load_pack
    from engine.compute import rupees
    value = load_pack(period)['rules'][key]['value']
    if re.fullmatch(r'\d{4}-\d\d-\d\d', str(value)):
        day = date.fromisoformat(value)
        return f'{day.day} {day:%B %Y}'
    return rupees(value) if Decimal(str(value)) >= 1000 else str(value)


def build_guides(out, version):
    """web/guides/*.html -> plain pages with no scripts, plus the site map and the summary for AI tools."""
    (out / 'guides').mkdir()
    found = []
    for source in sorted((WEB / 'guides').glob('*.html')):
        text = re.sub(r'\{\{([\w-]+)\.(\w+)\}\}', lambda m: fact(m[1], m[2]), source.read_text(encoding='utf-8'))
        title, about = (re.search(rf'<!-- {k}: (.+?) -->', text)[1] for k in ('title', 'about'))
        found.append((source.stem, title, about))
        body = re.sub(r'<!-- .+? -->\n', '', text)
        url, safe = f'{SITE}guides/{source.stem}.html', lambda s: html.escape(s, quote=True)
        (out / 'guides' / source.name).write_text(f"""<!doctype html>
<html lang="en-IN"><head><meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{html.escape(title)}</title><meta name="description" content="{safe(about)}"><meta name="theme-color" content="#1c5c4d">
<meta property="og:type" content="article"><meta property="og:title" content="{safe(title)}"><meta property="og:description" content="{safe(about)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}cover.jpg"><meta name="twitter:card" content="summary_large_image">
<link rel="canonical" href="{url}"><link rel="icon" href="../static/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="../static/theme.css?v={version}"><link rel="stylesheet" href="../static/online.css?v={version}"></head>
<body><main class="guide"><p class="guide-top"><a href="../"><img src="../static/favicon.svg" width="34" height="34" alt=""><img src="../static/logo.svg" width="150" height="29" alt="KhudTaxBharo"></a> Guides</p><h1>{html.escape(title)}</h1>
{body}<section class="guide-end"><h2>Work it out for your own figures</h2><p>KhudTaxBharo is free and needs no account, and your figures stay on your device.</p><p><a class="btn primary" href="../">Open KhudTaxBharo</a></p></section>
<p class="muted small">Dates and amounts come from the tax rules in KhudTaxBharo. Check them on the <a href="https://www.incometax.gov.in/iec/foportal/">Income Tax portal</a> before you act. KhudTaxBharo is a helper, not a tax adviser, and is not connected to the Income Tax Department.</p></main></body></html>
""", encoding='utf-8', newline='\n')
    pages = [SITE] + [f'{SITE}guides/{g}.html' for g, _, _ in found]
    (out / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{p}</loc></url>\n' for p in pages) + '</urlset>\n', encoding='utf-8', newline='\n')
    (out / 'llms.txt').write_text('# KhudTaxBharo\n\n> Free, open-source app for doing your own Indian income-tax return (ITR-1 to ITR-4). Runs in the browser or on Windows, Mac and Linux. No account; figures stay on the device.\n\n'
        'It reads Form 16, AIS and broker tax reports, compares the old and new regimes, explains 143(1) notices, and lists each value to copy to the Income Tax portal. It does not file the return itself. It is a helper, not a tax adviser, and is not connected to the Income Tax Department.\n\n'
        f'- [Open the app]({SITE})\n- [Source code](https://github.com/Servzik/KhudTaxBharo)\n\n## Guides\n\n' + ''.join(f'- [{t}]({SITE}guides/{g}.html): {a}\n' for g, t, a in found), encoding='utf-8', newline='\n')
    (out / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}sitemap.xml\n', encoding='utf-8', newline='\n')
    for p in (WEB / 'verify').glob('*'):      # files that prove to Google and Bing that the site is ours
        shutil.copy(p, out / p.name)
    return found


def home_page(static):
    """The home page as the app itself draws it, so it is on screen before the tax engine is. None without Node.js."""
    node = shutil.which('node')
    if not node:
        print('Node.js was not found: the page will show a loading screen first.')
        return None
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from fastapi.testclient import TestClient
    from api.app import create_app
    from api.rules import load_pack
    with tempfile.TemporaryDirectory() as folder, TestClient(create_app(Path(folder) / 'none.vault'), base_url='http://127.0.0.1') as client:
        session = client.get('/api/session').json()
        client.headers['X-ITR-Token'] = session['token']
        home = client.get('/api/returns/demo-simple').json()
        tax = client.post('/api/preview', json={'profile': {'id': 'draft', 'period': session['suggested'], 'residency': 'ROR', 'residency_confirmed': True, 'business_mode': 'none', 'foreign_assets': False, 'income_types': []},
                                                'entries': [{'category': 'salary', 'amount': '1500000', 'evidence': {'confirmed': True}}]}).json()
    given = {'folder': str(static), 'scripts': ['app.js', 'guided.js', 'scenes.js', 'support.js', 'explain.js', 'motion.js', 'screens.js'], 'session': session, 'home': home, 'tax': tax}
    done = subprocess.run([node, str(WEB / 'home.js')], input=json.dumps(given), capture_output=True, text=True, encoding='utf-8', timeout=60)
    if done.returncode:
        raise SystemExit('The home page could not be drawn:\n' + done.stderr[-1500:])
    drawn = json.loads(done.stdout)
    actions = re.compile(r'(<div class="hero-actions">)(.*?)(</div>)', re.S)
    page = re.sub(r'<footer.*?</footer>', '', drawn['first'], flags=re.S)      # its links go to other sites, and the page itself promises not to
    page = replace(page, '<div id="quick-out" aria-live="polite"></div>', f'<div id="quick-out" aria-live="polite">{drawn["tax"]}</div>')
    page = re.sub(r'on this (?:computer|device)', 'in this browser', page)
    return {'page': page, 'returning': actions.search(drawn['returning'])[2], 'until': load_pack(session['suggested'])['rules']['belated_end']['value']}


def build(out=OUT, with_runtime=True):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    size = runtime(out / 'pyodide') if with_runtime else 0
    bundle = app_bundle()
    (out / 'app.zip').write_bytes(bundle)

    static = out / 'static'
    shutil.copytree(ROOT / 'ui', static, ignore=shutil.ignore_patterns('index.html'))
    for name in ('boot.js', 'engine.js', 'online.js', 'online.css'):
        shutil.copy(WEB / name, static / name)
    for p in static.glob('*.css'):
        p.write_text(p.read_text(encoding='utf-8').replace('/static/', ''), encoding='utf-8', newline='\n')
    for p in static.glob('*.js'):
        text = p.read_text(encoding='utf-8').replace('/static/', 'static/').replace('href="/"', 'href="./"')
        p.write_text(text, encoding='utf-8', newline='\n')

    # One version for everything, so a cached old script never meets a new engine.
    digest = hashlib.sha256(bundle)
    for p in sorted(static.iterdir()):
        digest.update(p.name.encode() + p.read_bytes())
    digest.update(LOCK.read_bytes())
    version = digest.hexdigest()[:12]

    page = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
    for name in ('theme.css',):
        page = replace(page, f'href="/static/{name}"', f'href="static/{name}?v={version}"')
    for name in ('app.js', 'guided.js', 'scenes.js', 'support.js', 'explain.js', 'motion.js', 'screens.js'):
        page = replace(page, f'src="/static/{name}"', f'src="static/{name}?v={version}"')
    page = replace(page, 'href="/static/favicon.svg"', 'href="static/favicon.svg"')
    page = replace(page, '<meta charset="UTF-8">', f'<meta charset="UTF-8"><meta http-equiv="Content-Security-Policy" content="{CSP}"><meta name="referrer" content="no-referrer">')
    page = replace(page, '  <script src="static/app.js', f'  <script src="static/boot.js?v={version}" data-version="{version}" defer></script>\n  <script src="static/app.js')
    # What WhatsApp, X, LinkedIn and others show for a shared link. They do not run scripts, and need full addresses.
    title, about = (re.search(p, page)[1] for p in ('<title>([^<]+)</title>', 'name="description" content="([^"]+)"'))
    card = [('property', 'og:type', 'website'), ('property', 'og:site_name', 'KhudTaxBharo'), ('property', 'og:url', SITE), ('property', 'og:title', title),
            ('property', 'og:description', about), ('property', 'og:image', SITE + 'cover.jpg'), ('property', 'og:image:width', '1280'), ('property', 'og:image:height', '640'),
            ('property', 'og:image:alt', 'KhudTaxBharo: do your own income-tax return. A green stamp shows a rupee sign that a pen turns into a tick.'),
            ('name', 'twitter:card', 'summary_large_image'), ('name', 'twitter:image', SITE + 'cover.jpg')]
    page = replace(page, '</title>', '</title>\n' + '\n'.join(f'  <meta {kind}="{name}" content="{text}">' for kind, name, text in card))
    shutil.copy(ROOT / 'docs' / 'images' / 'cover.jpg', out / 'cover.jpg')
    guides = build_guides(out, version)
    about = INTRO + '<h3>Guides</h3><ul>' + ''.join(f'<li><a href="guides/{g}.html">{t}</a></li>' for g, t, _ in guides) + '</ul></details>'
    facts = {'@context': 'https://schema.org', '@type': 'SoftwareApplication', 'name': 'KhudTaxBharo', 'url': SITE, 'description': about, 'applicationCategory': 'FinanceApplication',
             'operatingSystem': 'Web, Windows, macOS, Linux', 'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'INR'}, 'license': 'https://www.gnu.org/licenses/agpl-3.0.html',
             'sameAs': ['https://github.com/Servzik/KhudTaxBharo'], 'image': SITE + 'cover.jpg', 'inLanguage': 'en-IN', 'areaServed': 'IN'}
    page = replace(page, '</head>', '  <script type="application/ld+json">' + json.dumps(facts, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n</head>')
    page = replace(page, '</head>', f'  <link rel="stylesheet" href="static/online.css?v={version}">\n  <script src="static/online.js?v={version}" defer></script>\n</head>')
    page = replace(page, '<p>Opening your local workspace…</p>', LOADING + about)
    home = home_page(static)
    if home:
        whole = re.search(r'<div id="app">.*?</main></div>', page, re.S)[0]
        main = replace(home['page'], '</main>', about + '</main>')
        page = replace(page, whole, f'<div id="app" data-until="{home["until"]}">{main}</div>\n  <template id="home-returning">{home["returning"]}</template>\n'
                       f'  <div class="boot-line" aria-hidden="true"><i></i></div>\n  <div class="boot-wait" id="boot-wait" role="status" hidden><strong>One moment</strong>{LOADING}</div>')
        page = replace(page, '<body>', '<body data-screen="home">')
    if '/static/' in page:
        raise SystemExit('A /static/ link was left in the page.')
    (out / 'index.html').write_text(page, encoding='utf-8', newline='\n')
    (out / '.nojekyll').write_text('', encoding='utf-8')
    for name in ('LICENSE', 'NOTICE.md'):
        shutil.copy(ROOT / name, out / name)
    print(f'Built {out} version {version}: runtime {size / 1e6:.1f} MB, app {len(bundle) / 1e6:.2f} MB')


def serve(port):
    from functools import partial
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Handler(SimpleHTTPRequestHandler):
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript', '.js': 'text/javascript', '.wasm': 'application/wasm'}

        def log_message(self, *args):
            pass

    print(f'http://127.0.0.1:{port}/', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), partial(Handler, directory=str(OUT))).serve_forever()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Build the online edition')
    parser.add_argument('--update-lock', action='store_true')
    parser.add_argument('--serve', type=int, metavar='PORT')
    args = parser.parse_args()
    if args.update_lock:
        update_lock()
        sys.exit()
    build()
    if args.serve:
        serve(args.serve)
