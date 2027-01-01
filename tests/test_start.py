"""Starting the desktop version on Windows, Mac and Linux, and the files people download."""
import io
import os
import shutil
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path

import pytest

from tools import bootstrap
from tools.package_release import NAMES, build

ROOT = Path(__file__).resolve().parents[1]
STARTERS = [n for n in ('start-khudtaxbharo.sh', 'Start KhudTaxBharo.command') if (ROOT / n).exists()]      # each download carries only its own
UNIX = pytest.mark.skipif(os.name == 'nt', reason='Mac and Linux only')


@pytest.fixture
def app(tmp_path, monkeypatch):
    """A folder that looks freshly unzipped, with the slow steps recorded instead of run."""
    (tmp_path / 'requirements.txt').write_text('fastapi==1\nrapidocr_onnxruntime>=1.2\n', encoding='utf-8')
    calls = []
    monkeypatch.setattr(bootstrap, 'ROOT', tmp_path)
    monkeypatch.setattr(bootstrap, 'run', lambda *cmd: calls.append(' '.join(map(str, cmd))) or 0)
    monkeypatch.setattr(bootstrap, 'make_venv', lambda: calls.append('venv') or bootstrap.venv_python().parent.mkdir(parents=True, exist_ok=True) or bootstrap.venv_python().touch())
    return tmp_path, calls


def test_sets_up_once_then_only_when_the_parts_change(app):
    root, calls = app
    bootstrap.prepare()
    assert calls[0] == 'venv' and 'requirements.txt' in calls[1] and len(calls) == 2
    bootstrap.prepare()
    assert len(calls) == 2                                  # nothing to do the second time
    (root / 'requirements.txt').write_text('fastapi==2\n', encoding='utf-8')
    bootstrap.prepare()
    assert len(calls) == 3 and calls[2] != 'venv'           # an update installs its new parts


def test_accepts_the_mark_left_by_the_windows_starter(app):
    root, calls = app
    bootstrap.prepare()
    stamp = root / '.venv' / '.itr-deps-ready'
    stamp.write_bytes(b'\xef\xbb\xbf' + stamp.read_text().strip().lower().encode() + b'\r\n')
    bootstrap.prepare()
    assert len(calls) == 2


def test_still_starts_when_text_recognition_cannot_be_installed(app, monkeypatch, capsys):
    root, calls = app
    monkeypatch.setattr(bootstrap, 'run', lambda *cmd: calls.append(' '.join(map(str, cmd))) or (1 if 'requirements.txt' in str(cmd[-1]) else 0))
    bootstrap.prepare()
    lite = Path(calls[-1].split()[-1])
    assert 'rapidocr' not in calls[-1] and lite.name == 'without-ocr.txt' and 'rapidocr' not in lite.read_text()
    assert 'scanned' in capsys.readouterr().out.lower()


def test_says_so_when_nothing_can_be_installed(app, monkeypatch):
    monkeypatch.setattr(bootstrap, 'run', lambda *cmd: 1)
    with pytest.raises(SystemExit, match='internet'):
        bootstrap.prepare()
    assert not (app[0] / '.venv' / '.itr-deps-ready').exists()       # so the next start tries again


def test_old_python_gets_a_plain_answer(monkeypatch):
    monkeypatch.setattr(sys, 'version_info', (3, 9, 6))
    with pytest.raises(SystemExit, match='3.12'):
        bootstrap.main([])


def test_opens_the_copy_that_is_already_running(monkeypatch):
    opened = []
    monkeypatch.setattr(bootstrap, 'prepare', lambda offline=False: None)
    monkeypatch.setattr(bootstrap, 'current_build', lambda: 'abc')
    monkeypatch.setattr(bootstrap, 'session', lambda port: {'build': 'abc'})
    monkeypatch.setattr(bootstrap, 'open_browser', opened.append)
    monkeypatch.setattr(bootstrap.subprocess, 'Popen', lambda *a, **k: pytest.fail('started a second copy'))
    assert bootstrap.main([]) == 0 and opened == ['http://127.0.0.1:8765']


def test_another_program_on_the_port_is_named_as_the_problem(monkeypatch):
    monkeypatch.setattr(bootstrap, 'prepare', lambda offline=False: None)
    monkeypatch.setattr(bootstrap, 'session', lambda port: None)
    monkeypatch.setattr(bootstrap, 'port_in_use', lambda port: True)
    with pytest.raises(SystemExit, match='--port 8766'):
        bootstrap.main([])


def test_an_older_copy_is_replaced_or_the_person_is_told(monkeypatch):
    monkeypatch.setattr(bootstrap, 'prepare', lambda offline=False: None)
    monkeypatch.setattr(bootstrap, 'current_build', lambda: 'new')
    monkeypatch.setattr(bootstrap, 'session', lambda port: {'build': 'old'})
    monkeypatch.setattr(bootstrap, 'stop_old_copy', lambda port: False)
    with pytest.raises(SystemExit, match='older'):
        bootstrap.main([])


# ---------------------------------------------------------------- the starter files

def test_starters_keep_unix_line_endings_and_run_permission():
    for name in STARTERS:
        assert b'\r' not in (ROOT / name).read_bytes() and (ROOT / name).read_bytes().startswith(b'#!/bin/sh\n')
    if shutil.which('git') and (ROOT / '.git').exists():
        assert len(STARTERS) == 2
        listed = subprocess.run(['git', 'ls-files', '-s', 'start-khudtaxbharo.sh', 'Start KhudTaxBharo.command'], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
        assert len(listed) == 2 and all(line.startswith('100755') for line in listed)


def fake_python(folder, name, good):
    p = folder / name
    p.write_text(f'#!/bin/sh\ncase "$1" in -c) exit {0 if good else 1};; esac\necho "$0 $@"\n', encoding='utf-8')
    p.chmod(0o755)


@UNIX
def test_the_starter_picks_a_new_enough_python(tmp_path):
    app, bins = tmp_path / 'my app', tmp_path / 'bin'          # a space in the path, as in "KhudTaxBharo 1.2"
    app.mkdir(), bins.mkdir()
    for name in STARTERS:
        shutil.copy(ROOT / name, app)
    fake_python(bins, 'python3', False), fake_python(bins, 'python3.13', True)
    for tool in ('dirname', 'uname'):                         # nothing else: this computer's own Python must not be found
        (bins / tool).symlink_to(shutil.which(tool))
    env = {'PATH': str(bins), 'HOME': str(tmp_path), 'KHUDTAXBHARO_ONLY_PATH': '1'}
    for name in STARTERS:
        out = subprocess.run([str(app / name), '--port', '9000'], capture_output=True, text=True, env=env, cwd='/')
        assert out.returncode == 0 and out.stdout.strip().endswith('python3.13 tools/bootstrap.py --port 9000'), out
    (bins / 'python3.13').unlink()
    out = subprocess.run([str(app / 'start-khudtaxbharo.sh')], capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
    assert out.returncode == 1 and '3.12' in out.stderr


# ---------------------------------------------------------------- the downloads

@pytest.fixture(scope='module')
def downloads(tmp_path_factory):
    if not shutil.which('git') or not (ROOT / '.git').exists():
        pytest.skip('needs the git checkout')
    out = tmp_path_factory.mktemp('dist')
    tree = subprocess.run(['git', 'write-tree'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    build('9.9.9', out, tree)
    return out


def contents(path):
    """name -> can it be run?"""
    if path.suffix == '.zip':
        with zipfile.ZipFile(path) as z:
            return {i.filename: bool((i.external_attr >> 16) & 0o111) for i in z.infolist() if not i.is_dir()}
    with tarfile.open(path) as t:
        return {m.name: bool(m.mode & 0o111) for m in t.getmembers() if m.isfile()}


@pytest.mark.parametrize('system,starter,absent', [
    ('Windows', 'Start KhudTaxBharo.cmd', ['start-khudtaxbharo.sh', 'Start KhudTaxBharo.command']),
    ('Mac', 'Start KhudTaxBharo.command', ['Start KhudTaxBharo.cmd', 'run.ps1']),
    ('Linux', 'start-khudtaxbharo.sh', ['Start KhudTaxBharo.cmd', 'run.ps1', 'Start KhudTaxBharo.command']),
])
def test_each_download_has_its_own_starter_only(downloads, system, starter, absent):
    files = contents(downloads / NAMES[system])
    inside = {name.split('/', 1)[1]: run for name, run in files.items()}
    assert all(name.startswith('KhudTaxBharo-9.9.9/') for name in files)
    assert starter in inside and not set(absent) & set(inside)
    assert system == 'Windows' or inside[starter] and inside['start-khudtaxbharo.sh']
    assert {'cli.py', 'LICENSE', 'requirements.txt', 'ui/index.html', 'tools/bootstrap.py'} <= set(inside)


def test_checksums_cover_every_download(downloads):
    from hashlib import sha256
    listed = dict(reversed(line.split()) for line in (downloads / 'SHA256SUMS.txt').read_text().splitlines())
    assert set(listed) == set(NAMES.values()) and all(sha256((downloads / n).read_bytes()).hexdigest() == h for n, h in listed.items())


@UNIX
@pytest.mark.parametrize('how', ['ctrl-c', 'close the window', 'terminate'])
def test_nothing_keeps_running_after_it_is_closed(tmp_path, how):
    """A stand-in server, started through the real main() inside a real terminal."""
    import pty
    import signal
    import socket
    import time
    (tmp_path / 'cli.py').write_text("import http.server,json,socketserver\nclass H(http.server.BaseHTTPRequestHandler):\n    def do_GET(self):\n        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({'token':'x','build':'b'}).encode())\n    def log_message(self,*a): pass\nimport sys\nsocketserver.TCPServer(('127.0.0.1',int(sys.argv[-1])),H).serve_forever()\n")
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    # A plain TCPServer above: HTTPServer looks up this computer's name first, which can take half a minute on a Mac.
    code = f"import sys; sys.path.insert(0, {str(ROOT)!r}); from pathlib import Path; from tools import bootstrap as b; b.ROOT = Path({str(tmp_path)!r}); b.prepare = lambda offline=False: None; b.venv_python = lambda: sys.executable; raise SystemExit(b.main(['--port', '{port}', '--no-browser']))"
    if how == 'terminate':                                   # no terminal at all, as when a system tool stops it
        started = subprocess.Popen([sys.executable, '-c', code], start_new_session=True)
        pid, terminal = started.pid, None
    else:
        pid, terminal = pty.fork()
        if pid == 0:
            signal.signal(signal.SIGINT, signal.SIG_DFL)     # a background test run hands down "ignore Ctrl+C"
            os.execv(sys.executable, [sys.executable, '-c', code])
    deadline = time.time() + 30
    while not bootstrap.port_in_use(port) and time.time() < deadline:
        time.sleep(0.1)
    time.sleep(1)
    assert bootstrap.port_in_use(port)
    if how == 'ctrl-c':
        os.write(terminal, b'\x03')
    elif how == 'terminate':
        os.kill(pid, signal.SIGTERM)
    else:
        os.close(terminal)
    deadline = time.time() + 15
    while bootstrap.port_in_use(port) and time.time() < deadline:
        time.sleep(0.1)
    stopped = not bootstrap.port_in_use(port)
    os.waitpid(pid, 0) if stopped else os.kill(pid, signal.SIGKILL)
    assert stopped
