"""The look has to stay readable: text size, contrast, and one stylesheet."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / 'ui' / 'theme.css').read_text(encoding='utf-8')


def tokens(block):
    return dict(re.findall(r'--([\w-]+):(#[0-9a-f]{3,6})\b', block))


APP = tokens(CSS[CSS.index(':root{'):CSS.index('/* ---------- base')])


def contrast(a, b):
    def light(c):
        c = c[1:] if len(c) == 7 else ''.join(x * 2 for x in c[1:])
        v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    hi, lo = sorted((light(a), light(b)), reverse=True)
    return (hi + .05) / (lo + .05)


TEXT = [(ink, on) for on in ('page', 'sheet', 'sunk', 'brand-wash') for ink in ('ink', 'soft', 'brand')] + [
    ('on-brand', 'brand'), ('on-brand', 'brand-press'), ('amber-ink', 'amber-wash'),
    ('leaf', 'leaf-wash'), ('leaf', 'sheet'), ('leaf', 'page'), ('chilli', 'chilli-wash'), ('chilli', 'sheet')] + [
    (ink, on) for on in ('iris-1', 'iris-2', 'iris-3', 'iris-4', 'iris-5', 'peacock-wash', 'indigo-wash', 'rani-wash') for ink in ('ink', 'soft', 'brand')] + [
    ('on-brand', tone) for tone in ('peacock', 'indigo', 'rani')]      # the number on each card's seal


def test_text_and_field_borders_can_be_read():
    theme = APP
    weak = {f'{a} on {b}': round(contrast(theme[a], theme[b]), 2) for a, b in TEXT if contrast(theme[a], theme[b]) < 4.5}
    weak.update({f'field on {b}': round(contrast(theme['field'], theme[b]), 2) for b in ('page', 'sheet') if contrast(theme['field'], theme[b]) < 3})
    assert not weak


def test_words_stay_readable_over_the_waves_in_the_paper():
    strength = float(re.search(r'stroke-opacity="([\d.]+)"', (ROOT / 'ui' / 'paper-waves.svg').read_text(encoding='utf-8'))[1])
    mix = lambda a, b: '#' + ''.join(f'{round(int(a[i:i + 2], 16) * strength + int(b[i:i + 2], 16) * (1 - strength)):02x}' for i in (1, 3, 5))
    printed = [(tone, f'{tone}-wash') for tone in ('peacock', 'indigo', 'rani')] + [(tone, f'iris-{k}') for k, tone in enumerate(('brand', 'peacock', 'indigo', 'rani', 'marigold'), 1)]
    for tone, paper in printed:
        under = mix(APP[tone], APP[paper])
        assert contrast(APP['ink'], under) >= 7 and contrast(APP['soft'], under) >= 4.5, paper


def test_the_paper_is_the_one_the_brand_tool_draws_and_is_light_to_load(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / 'tools'))
    import make_brand
    for name in ('waves', 'frame', 'ring'):
        text = (ROOT / 'ui' / f'paper-{name}.svg').read_text(encoding='utf-8')
        assert text == getattr(make_brand, name)() + '\n', f'Run tools/make_brand.py: paper-{name}.svg is not what it draws.'
        assert len(text) < 10_000 and f'url(paper-{name}.svg)' in CSS
    assert make_brand.INKS == tuple(APP[x] for x in ('brand', 'peacock', 'indigo', 'rani', 'marigold')) and make_brand.PAPER == APP['sheet']


def test_no_text_is_smaller_than_13_pixels():
    sizes = [float(x) * 16 for x in re.findall(r'(?:font-size:|--s\d+:)(\d*\.\d+|\d+)rem', CSS)] + [float(x) for x in re.findall(r'font-size:(\d+(?:\.\d+)?)px', CSS)]
    assert sizes and min(sizes) >= 13


def test_the_design_is_light_on_every_device():
    assert 'prefers-color-scheme' not in CSS and 'color-scheme:light;' in CSS


def test_a_device_that_asks_for_less_motion_gets_none():
    everything = '{animation:none!important;transition:none!important}'
    assert '@media (prefers-reduced-motion:reduce){*,*::before,*::after' + everything in CSS
    motion = (ROOT / 'ui' / 'motion.js').read_text(encoding='utf-8')
    for name in ('flyCoin', 'petals', 'playAgain'):
        assert re.search(rf'function {name}\([^)]*\) {{\n  if \([^\n]*still\(\)', motion), name


def test_every_link_in_the_foot_has_a_symbol():
    screens = (ROOT / 'ui' / 'screens.js').read_text(encoding='utf-8')
    foot = screens[screens.index('const footer = '):].split('\n')[0]
    links = re.findall(r'(?:<button[^>]*>|<a [^>]*>|filedLink\()(.{0,24})', foot)
    assert len(links) == 6 and all('ic(' in x for x in links), links
    for name in re.findall(r"ic\('(\w+)'\)", foot):
        assert re.search(rf'^  {name}: ', screens, re.M), name      # an unknown name would draw three dots
    assert 'desktop' not in (ROOT / 'web' / 'online.js').read_text(encoding='utf-8').lower()      # the online version does not send people elsewhere


def test_nothing_moves_for_ever():
    """Things that keep moving by themselves make some people dizzy. The rings rest until the mouse is over them."""
    assert 'infinite' not in CSS
    motion = (ROOT / 'ui' / 'motion.js').read_text(encoding='utf-8')
    assert re.search(r"function towards\([^)]*\) {\n  if \(still\(\)", motion)


def test_every_step_picture_rests_as_it_was_drawn():
    used = set(re.findall(r'class="(go-\w+)"', (ROOT / 'ui' / 'scenes.js').read_text(encoding='utf-8')))
    assert used
    for name in used:
        frames = re.search(rf'@keyframes {name}{{(.+)}}\n', CSS)[1]
        end = re.search(r'100%{([^}]*)}', frames)      # with no last frame, it ends as drawn
        assert not end or set(end[1].split(';')) <= {'transform:none', 'transform:rotateY(1turn)', 'opacity:1', 'stroke-dashoffset:0'}, (name, end[1])
        assert 'infinite' not in re.search(rf'\.scene \.{name}{{([^}}]*)}}', CSS)[1], name


def test_the_page_uses_one_stylesheet_and_no_emoji_icons():
    assert re.findall(r'<link rel="stylesheet" href="/static/([\w.]+)"', (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')) == ['theme.css']
    for name in ('guided.js', 'screens.js'):
        assert not re.search('[\U0001F300-\U0001FAFF]', (ROOT / 'ui' / name).read_text(encoding='utf-8')), name
