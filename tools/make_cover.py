"""Make docs/images/cover.jpg, the picture shown when a link to TaxoraX is shared.

    python tools/make_cover.py

Needs Edge or Chrome. The words and colours are in tools/cover.html. After a change, upload the
picture again on GitHub: Settings -> General -> Social preview.
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'images' / 'cover.jpg'
SIZE = (1280, 640)
BROWSERS = ('msedge', 'chrome', 'google-chrome', 'chromium', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
            r'C:\Program Files\Google\Chrome\Application\chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')


def main():
    browser = next((shutil.which(b) or (b if Path(b).exists() else None) for b in BROWSERS if shutil.which(b) or Path(b).exists()), None)
    if not browser:
        raise SystemExit('Edge or Chrome is needed to draw the cover.')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        shot = Path(folder) / 'cover.png'
        subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2', f'--window-size={SIZE[0]},{SIZE[1]}',
                        f'--user-data-dir={folder}/profile', f'--screenshot={shot}', (ROOT / 'tools' / 'cover.html').as_uri()], check=True, capture_output=True, timeout=60)
        picture = Image.open(shot).convert('RGB').resize(SIZE, Image.LANCZOS)
    picture.save(OUT, quality=90, optimize=True, progressive=True)
    print(f'{OUT.relative_to(ROOT)}: {picture.size[0]} x {picture.size[1]}, {OUT.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
