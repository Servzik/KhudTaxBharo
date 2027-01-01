"""Start KhudTaxBharo on Windows, Mac or Linux: set it up the first time, then open it in the browser.

    python3 tools/bootstrap.py [--port 8765] [--no-browser] [--offline]

The Mac and Linux starters call this. It uses only what comes with Python, and keeps to syntax that an old
Python can still read, so that a too-old one gets a plain answer instead of an error.
"""
import argparse
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Some Linux systems ship Python without the part that installs add-ons. This is that part, from PyPI, checked by its hash.
PIP_URL = 'https://files.pythonhosted.org/packages/81/58/267b69da183283de67d6f1567dca30b7725f556a5a96451a096e426097e4/pip-26.3.1-py3-none-any.whl'
PIP_SHA256 = '5a08f47025d7d2502ca1434017098ba9ad26ab253cbfde8065aa4accc0d22afb'


def run(*command):
    return subprocess.run([str(c) for c in command], cwd=str(ROOT)).returncode


def venv_python():
    return ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def make_venv():
    folder = ROOT / '.venv'
    try:
        import ensurepip  # noqa: F401  (missing on Debian and Ubuntu until python3-venv is installed)
        if run(sys.executable, '-m', 'venv', folder) == 0:
            return
    except ImportError:
        pass
    wheel = folder / PIP_URL.rsplit('/', 1)[1]
    try:
        if run(sys.executable, '-m', 'venv', '--without-pip', folder) == 0:
            with urllib.request.urlopen(PIP_URL, timeout=60) as answer:
                body = answer.read()
            if hashlib.sha256(body).hexdigest() == PIP_SHA256:
                wheel.write_bytes(body)
                if run(venv_python(), str(wheel) + '/pip', 'install', '--quiet', '--no-index', wheel) == 0:
                    wheel.unlink()
                    return
    except OSError:
        pass
    shutil.rmtree(str(folder), ignore_errors=True)
    raise SystemExit('Python could not set up a private folder for KhudTaxBharo. On Ubuntu or Debian, run this and start again:\n\n    sudo apt install python3-venv\n')


def prepare(offline=False):
    """Create the private Python folder once, and install the parts again whenever requirements.txt changes."""
    if not venv_python().exists():
        print('Setting up KhudTaxBharo. This happens once and takes a few minutes.', flush=True)
        make_venv()
    needs, stamp = ROOT / 'requirements.txt', ROOT / '.venv' / '.itr-deps-ready'
    wanted = hashlib.sha256(needs.read_bytes()).hexdigest().upper()
    if stamp.exists() and stamp.read_text(encoding='utf-8-sig').strip().upper() == wanted:
        return
    print('Installing the parts KhudTaxBharo needs (first start, or after an update)...', flush=True)
    source = ['--no-index', '--find-links', ROOT / 'wheelhouse'] if offline else []
    install = [venv_python(), '-m', 'pip', 'install', '--disable-pip-version-check'] + source + ['-r']
    if run(*(install + [needs])) != 0:
        lite = ROOT / '.venv' / 'without-ocr.txt'
        lite.write_text('\n'.join(l for l in needs.read_text(encoding='utf-8').splitlines() if not l.startswith('rapidocr')) + '\n', encoding='utf-8')
        if run(*(install + [lite])) != 0:
            raise SystemExit('The parts could not be installed. Check your internet connection and start KhudTaxBharo again.')
        print('\nEverything is ready except reading scanned (photo) PDFs, which this computer does not support. Digital PDFs work.\n', flush=True)
    stamp.write_text(wanted, encoding='utf-8')


def current_build():
    done = subprocess.run([str(venv_python()), '-c', 'from api.build import code_build; print(code_build())'], cwd=str(ROOT), stdout=subprocess.PIPE)
    return done.stdout.decode().strip()


def session(port):
    """What a running KhudTaxBharo says about itself, or None."""
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/api/session' % port, timeout=2) as answer:
            found = json.loads(answer.read().decode())
        return found if isinstance(found, dict) and 'token' in found else None
    except (OSError, ValueError):
        return None


def port_in_use(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(('127.0.0.1', port)) == 0


def stop_old_copy(port):
    """Stop a KhudTaxBharo server left over from before an update. Only a process that is running our cli.py."""
    if os.name == 'nt' or not shutil.which('lsof'):
        return False
    pids = subprocess.run(['lsof', '-ti', 'tcp:%d' % port, '-sTCP:LISTEN'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode().split()
    for pid in pids:
        command = subprocess.run(['ps', '-o', 'command=', '-p', pid], stdout=subprocess.PIPE).stdout.decode()
        if 'cli.py run' not in command:
            return False
        os.kill(int(pid), 15)
    for _ in range(40):
        if not port_in_use(port):
            return True
        time.sleep(0.25)
    return False


def open_browser(url):
    if sys.platform.startswith('linux') and not (os.environ.get('DISPLAY') or os.environ.get('WAYLAND_DISPLAY')):
        return                                            # no desktop: a text browser would take over the terminal
    try:
        webbrowser.open(url)
    except webbrowser.Error:
        pass


def _stop(number, frame):
    raise KeyboardInterrupt


def main(argv=None):
    if tuple(sys.version_info[:2]) < (3, 12):
        raise SystemExit('KhudTaxBharo needs Python 3.12 or newer. This is Python %d.%d. Get a newer one from https://www.python.org/downloads/ and start again.' % tuple(sys.version_info[:2]))
    parser = argparse.ArgumentParser(description='Start KhudTaxBharo.')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--no-browser', action='store_true', help='do not open the browser')
    parser.add_argument('--offline', action='store_true', help='install from the wheelhouse folder instead of the internet')
    args = parser.parse_args(argv)
    url = 'http://127.0.0.1:%d' % args.port
    prepare(args.offline)
    running = session(args.port)
    if running:
        if running.get('build') == current_build():
            print('KhudTaxBharo is already running at ' + url, flush=True)
            if not args.no_browser:
                open_browser(url)
            return 0
        print('KhudTaxBharo was updated since it started. Restarting it...', flush=True)
        if not stop_old_copy(args.port):
            raise SystemExit('An older KhudTaxBharo is still open. Close its window, then start KhudTaxBharo again.')
    elif port_in_use(args.port):
        raise SystemExit('Another program is using port %d. Close it, or start KhudTaxBharo with: --port %d' % (args.port, args.port + 1))

    for name in ('SIGTERM', 'SIGHUP'):                    # stopped by the system, or its window closed: take the server down too
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), _stop)
    server = subprocess.Popen([str(venv_python()), 'cli.py', 'run', '--port', str(args.port)], cwd=str(ROOT))
    try:
        for _ in range(240):
            if server.poll() is not None:
                raise SystemExit('KhudTaxBharo could not start. The lines above say why.')
            if session(args.port):
                break
            time.sleep(0.25)
        print('\n==========================================\n KhudTaxBharo is ready: %s\n Keep this window open while you use it.\n Close it, or press Ctrl+C, to stop.\n==========================================\n' % url, flush=True)
        if not args.no_browser:
            open_browser(url)
        return server.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()
            try:
                server.wait(10)
            except subprocess.TimeoutExpired:
                server.kill()


if __name__ == '__main__':
    raise SystemExit(main())
