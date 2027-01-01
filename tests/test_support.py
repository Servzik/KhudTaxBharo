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
    assert text == c['link'] == 'upi://pay?pa=made.up-1@examplebank&pn=KhudTaxBharo&tn=KhudTaxBharo&cu=INR'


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


# ---- "Did KhudTaxBharo help?": a form on another site, opened only by the person
SCREENS = (ROOT / 'ui' / 'screens.js').read_text(encoding='utf-8')
PUBLIC_FORM = r'https://(forms\.gle/[A-Za-z0-9]+|docs\.google\.com/forms/d/e/[A-Za-z0-9_-]+/viewform)'


def test_only_the_public_link_of_the_form_is_ever_published():
    link = re.search(r"const FILED_FORM = '([^']*)';", SCREENS)[1]
    assert link == '' or re.fullmatch(PUBLIC_FORM, link)                       # the edit link is the owner's own
    for bad in ('https://docs.google.com/forms/d/1AbC/edit', 'https://docs.google.com/forms/d/e/1AbC/viewform?usp=pp_url&entry.1=x', 'http://forms.gle/abc'):
        assert not re.fullmatch(PUBLIC_FORM, bad)


def asked(form='https://forms.gle/abc', done=('verify',), stored=None, now='', sample=False, blocked=False):
    """Which of the two messages the filing page shows."""
    block = SCREENS[SCREENS.index('const FILED_FORM = '):SCREENS.index('function supportDialog()')]
    block = re.sub(r"const FILED_FORM = '[^']*';", f'const FILED_FORM = {json.dumps(form)};', block)
    read = "()=>{throw Error('blocked')}" if blocked else f'k=>k==="taxorax-filed"?{json.dumps(stored)}:null'
    code = f"""const SUPPORT={{upi:'a@bank'}},doneSteps=()=>{json.dumps(list(done))},isSample=()=>{json.dumps(sample)},state={{data:{{profile:{{id:'x'}}}}}},document={{addEventListener(){{}}}};
const localStorage={{getItem:{read},setItem(){{if({json.dumps(blocked)})throw Error('blocked')}}}};{block}
if({json.dumps(now)})answerFiled({json.dumps(now)});const html=afterFiling();console.log(html.includes('filed-title')?'filed':html.includes('support-title')?'donate':'nothing');"""
    return subprocess.run(['node', '-e', code], capture_output=True, text=True, encoding='utf-8', timeout=20, check=True).stdout.strip()


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
@pytest.mark.parametrize('given,shown', [
    ({}, 'filed'), ({'done': ['fill']}, 'nothing'), ({'sample': True}, 'nothing'),
    ({'form': ''}, 'donate'),                                                   # no form yet: as before
    ({'now': 'told'}, 'donate'), ({'now': 'no'}, 'nothing'),                    # after "No thanks", nothing more is asked in this visit
    ({'stored': 'told'}, 'donate'), ({'stored': 'no'}, 'donate'),
    ({'blocked': True}, 'filed'), ({'blocked': True, 'now': 'no'}, 'nothing')])
def test_one_question_at_a_time(given, shown):
    assert asked(**given) == shown


@pytest.mark.skipif(not shutil.which('node'), reason='needs Node.js')
@pytest.mark.parametrize('done,sample,shown', [(['fill'], False, False), (['verify'], True, False), (['fill', 'verify'], False, True)])
def test_the_filed_stamp_comes_only_after_e_verifying_a_real_return(done, sample, shown):
    block = SCREENS[SCREENS.index('function stampCard()'):SCREENS.index('const FILED_FORM = ')]
    code = f"""const doneSteps=()=>{json.dumps(done)},isSample=()=>{json.dumps(sample)},state={{data:{{profile:{{id:'x',name:'Asha'}}}}}},document={{addEventListener(){{}}}};
{block};const html=stampCard();console.log(html.includes('filed-stamp.png')&&!html.includes('Asha')?'shown':html);"""
    assert subprocess.run(['node', '-e', code], capture_output=True, text=True, encoding='utf-8', timeout=20, check=True).stdout.strip() == ('shown' if shown else '')
    assert '${stampCard()}' in (ROOT / 'ui' / 'guided.js').read_text(encoding='utf-8')


def test_the_form_learns_nothing_from_the_app():
    link = SCREENS[SCREENS.index('const filedLink = '):].split('\n', 1)[0]
    assert 'noreferrer' in link and '?' not in link.split('href=')[1].split('target')[0]      # no address and nothing filled in for the person
    block = SCREENS[SCREENS.index('const FILED_FORM = '):SCREENS.index('function supportCard()')]
    assert not re.search(r'fetch\(|sendBeacon|XMLHttpRequest|json\(|api\(', block)
