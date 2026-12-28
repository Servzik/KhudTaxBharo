"""Donations: the ID and the QR code always match, and nothing shows until an ID is set."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tools.set_upi import check, script

ROOT = Path(__file__).resolve().parents[1]


def config(text):
    return json.loads(re.search(r'const SUPPORT = (\{.*\});', text)[1])


def test_nothing_is_offered_without_an_id():
    assert config(script('')) == {'upi': '', 'link': '', 'qr': '', 'size': 0}


def test_the_qr_code_pays_the_id_that_is_shown():
    np, cv2 = pytest.importorskip('numpy'), pytest.importorskip('cv2')
    c = config(script('made.up-1@examplebank'))
    img = np.full((c['size'] + 8, c['size'] + 8), 255, np.uint8)            # four empty modules on every side, as the standard asks
    for x, y, n in re.findall(r'M(\d+) (\d+)h(\d+)v1', c['qr']):
        img[int(y) + 4, int(x) + 4:int(x) + 4 + int(n)] = 0
    text, *_ = cv2.QRCodeDetector().detectAndDecode(cv2.resize(img, None, fx=10, fy=10, interpolation=cv2.INTER_NEAREST))
    assert text == c['link'] == 'upi://pay?pa=made.up-1@examplebank&pn=TaxoraX&tn=TaxoraX&cu=INR'


@pytest.mark.parametrize('bad', ['', 'name', 'name@', '@bank', 'na me@bank', 'name@bank.com', 'a@b@c', "x'><script>@bank"])
def test_a_mistyped_id_is_refused(bad):
    with pytest.raises(ValueError):
        check(bad)


@pytest.mark.parametrize('phone', ['9000000000@bank', '919000000000@bank'])
def test_a_phone_number_is_not_published_by_accident(phone):
    with pytest.raises(ValueError, match='phone number'):
        check(phone)
    assert check(phone, allow_phone=True) == phone


def test_the_published_file_was_written_by_the_tool():
    text = (ROOT / 'ui' / 'support.js').read_text(encoding='utf-8')
    assert text == script(config(text)['upi'])


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
@pytest.mark.parametrize('upi,done,hidden,sample,shown', [
    ('a.b@bank', ['verify'], None, False, True), ('', ['verify'], None, False, False), ('a.b@bank', ['fill'], None, False, False),
    ('a.b@bank', ['verify'], 'no', False, False), ('a.b@bank', ['verify'], 'paid', False, False), ('a.b@bank', ['verify'], None, True, False)])
def test_the_card_waits_for_e_verification_and_stays_away_once_refused(upi, done, hidden, sample, shown):
    source = (ROOT / 'ui' / 'screens.js').read_text(encoding='utf-8')
    card = source[source.index('function supportCard()'):source.index('function supportDialog()')]
    code = f"""const SUPPORT={{upi:{json.dumps(upi)}}},doneSteps=()=>{json.dumps(done)},isSample=()=>{json.dumps(sample)},state={{data:{{profile:{{id:'x'}}}}}};
const localStorage={{getItem:()=>{json.dumps(hidden)}}};{card};console.log(supportCard()?'shown':'nothing');"""
    out = subprocess.run(['node', '-e', code], capture_output=True, text=True, timeout=20, check=True).stdout.strip()
    assert out == ('shown' if shown else 'nothing')
