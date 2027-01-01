"""Pack the downloads for a release: one file for each system, with only its own starter.

    python tools/package_release.py 1.2.0 dist

The names carry no version, so https://github.com/Servzik/KhudTaxBharo/releases/latest/download/KhudTaxBharo-Mac.zip always works.
"git archive" packs committed files only, so nothing private in the folder can slip in, and it keeps the starters' run permission.
"""
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {'Windows': 'KhudTaxBharo-Windows.zip', 'Mac': 'KhudTaxBharo-Mac.zip', 'Linux': 'KhudTaxBharo-Linux.tar.gz'}
LEAVE_OUT = {'Windows': ['start-khudtaxbharo.sh', 'Start KhudTaxBharo.command'], 'Mac': ['Start KhudTaxBharo.cmd', 'run.ps1'], 'Linux': ['Start KhudTaxBharo.cmd', 'run.ps1', 'Start KhudTaxBharo.command']}


def build(version, out, tree='HEAD'):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for system, name in NAMES.items():
        kind = 'zip' if name.endswith('.zip') else 'tar.gz'
        subprocess.run(['git', 'archive', '--format=' + kind, f'--prefix=KhudTaxBharo-{version}/', '-o', str((out / name).resolve()), tree, '--', '.', *(f':(exclude){f}' for f in LEAVE_OUT[system])],
                       cwd=ROOT, check=True)
    (out / 'SHA256SUMS.txt').write_text(''.join(f'{sha256((out / n).read_bytes()).hexdigest()}  {n}\n' for n in NAMES.values()), encoding='utf-8', newline='\n')
    return out


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    build(sys.argv[1], sys.argv[2])
    print(*sorted(p.name for p in Path(sys.argv[2]).iterdir()), sep='\n')
