"""Draw the KhudTaxBharo logo, app icon, stamps, stamp paper and share picture.

    python tools/make_brand.py          (needs Edge or Chrome for the two pictures)

No font is used for the name: every letter is a line traced by a flat pen held at one angle. The names of the
colours are in ui/theme.css. The stamp must never carry the national emblem, "India", "Revenue" or a price.
After a change, upload docs/images/cover.jpg again on GitHub: Settings -> General -> Social preview.
"""
import io
import math
import shutil
import subprocess
import tempfile
from itertools import count
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PI = math.pi
NIB, ANGLE, EDGE, SLANT, TOP, H = 28, 40, 6, .10, 168, 112
GREEN, NAVY, GOLD, AMBER, PAPER, DEEP, TAX = '#1c5c4d', '#14283e', '#e6ac45', '#f2c46d', '#fcfefb', '#163f38', '#2b8a70'
IDS = count(1)


def bez(p0, p1, p2, p3, n=14):
    return [tuple((1-t)**3*a + 3*(1-t)**2*t*b + 3*(1-t)*t*t*c + t**3*d for a, b, c, d in zip(p0, p1, p2, p3)) for t in (i/n for i in range(n+1))]


def line(spec):
    """[(x,y), ('L',x,y), ('C',x1,y1,x2,y2,x,y)] -> points"""
    pts = [spec[0]]
    for s in spec[1:]:
        if s[0] == 'L': pts += [(pts[-1][0] + (s[1]-pts[-1][0])*i/8, pts[-1][1] + (s[2]-pts[-1][1])*i/8) for i in range(1, 9)]
        else: pts += bez(pts[-1], (s[1], s[2]), (s[3], s[4]), (s[5], s[6]))[1:]
    return pts


def hull(points):
    points = sorted(set(points)); cross = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and cross(out[-2], out[-1], p) <= 0: out.pop()
            out.append(p)
        return out[:-1]
    return half(points) + half(points[::-1])


def sweep(spec, nib=NIB, angle=ANGLE, taper=(1, 1), slant=SLANT, at=(0, 0), scale=1):
    pts, out, n = line(spec), [], 0
    def corner(p, k):
        n = len(pts) - 1; t = k / n
        w = nib * min(1, taper[0] + (1-taper[0]) * min(1, t*4), taper[1] + (1-taper[1]) * min(1, (1-t)*4)) / 2
        a, e = math.radians(angle), EDGE / 2
        x, y = p[0] + slant*p[1], p[1]
        return [(at[0] + scale*(x + s*w*math.cos(a) - q*e*math.sin(a)), at[1] - scale*(y + s*w*math.sin(a) + q*e*math.cos(a))) for s in (-1, 1) for q in (-1, 1)]
    for k in range(len(pts)-1): out.append(hull([(round(x, 2), round(y, 2)) for x, y in corner(pts[k], k) + corner(pts[k+1], k+1)]))
    return ''.join('M' + 'L'.join(f'{x:g} {y:g}' for x, y in h) + 'z' for h in out if len(h) > 2)


stem = lambda x, top=TOP, foot=True: [(x, top), ('L', x, 20)] + ([('C', x, 2, x+9, -2, x+20, 9)] if foot else [('L', x, 0)])


LETTERS = {     # strokes, advance
 'K': ([stem(0, foot=False), [(66, 104), ('C', 50, 96, 22, 70, 6, 60)], [(16, 68), ('C', 34, 58, 46, 6, 88, 4)]], 92),
 'h': ([stem(0, foot=False), [(2, 52), ('C', 10, 84, 54, 112, 54, 66), ('L', 54, 20), ('C', 54, 2, 62, -2, 74, 9)]], 84),
 'u': ([[(-10, 82), ('C', -2, 90, 2, 92, 2, 78), ('L', 2, 32), ('C', 2, -8, 38, 0, 54, 34)], [(56, 90), ('L', 56, 20), ('C', 56, 2, 64, -2, 76, 9)]], 90),
 'd': ([[(56, 78), ('C', 40, 98, 0, 92, 0, 42), ('C', 0, -8, 40, -2, 56, 36)], stem(58)], 92),
 'T': ([[(0, TOP), ('L', 0, 24), ('C', 0, 4, -8, -4, -22, 4)]], 34),
 'a': ([[(54, 82), ('C', 38, 98, 0, 92, 0, 42), ('C', 0, -8, 38, -2, 55, 34)], [(56, 90), ('L', 56, 20), ('C', 56, 2, 64, -2, 76, 9)]], 90),
 'x': ([[(-2, 80), ('C', 10, 98, 20, 84, 32, 46), ('C', 44, 6, 54, -6, 74, 10)], [(68, 90), ('C', 52, 84, 16, 8, -4, 4)]], 90),
 'B': ([stem(0, foot=False), [(4, 160), ('C', 74, 172, 74, 92, 14, 90)], [(14, 90), ('C', 96, 98, 82, -14, 0, 4)]], 96),
 'r': ([[(-10, 82), ('C', -2, 90, 2, 92, 2, 78), ('L', 2, 0)], [(3, 48), ('C', 12, 80, 32, 100, 54, 80)]], 64),
 'o': ([[(32, 92), ('C', -12, 92, -12, -2, 32, -2), ('C', 76, -2, 76, 92, 32, 92)]], 70)}


def word(groups, gap=20, start=0):
    """[(text, colour)] -> svg paths, the x of every letter, and the total width"""
    x, svg, where = start, [], []
    for text, colour in groups:
        d = ''
        for ch in text:
            strokes, adv = LETTERS[ch]
            d += ''.join(sweep(s, at=(x, 0)) for s in strokes); where.append((ch, x)); x += adv + 6
        svg.append(f'<path fill="{colour}" d="{d}"/>'); x += gap
    return ''.join(svg), where, x - gap


LETTERS['T'] = ([[(0, TOP), ('L', 0, 2)]], 46)
LETTERS['K'] = ([stem(0, foot=False), [(68, 106), ('C', 52, 98, 24, 72, 6, 62)], [(16, 70), ('C', 36, 58, 48, 4, 92, 6)]], 98)


def wordmark(ink=DEEP, accent=TAX):
    body, where, W = word([('Khud', ink), ('Tax', accent), ('Bharo', ink)], gap=36)
    t = where[4][1] + SLANT*TOP
    bar = sweep([(-58, TOP-20), ('C', -30, TOP+10, 60, TOP+14, t-120, TOP+6), ('C', t-60, TOP+2, t+60, TOP+2, t+140, TOP+5), ('C', W-240, TOP+14, W-60, TOP+10, W+40, TOP+2), ('C', W+84, TOP-2, W+112, TOP+14, W+120, TOP+44)], slant=0, nib=34, angle=52, taper=(.12, .06))
    return f'{body}<path fill="{accent}" d="{bar}"/>', (-82, -232, W+226, 262)


def put(strokes, x=0, y=0, k=1, colour=DEEP, nib=26, angle=40, slant=.04, **kw):
    return f'<path fill="{colour}" d="' + ''.join(sweep(s, at=(x, -y), scale=k, nib=nib/k, angle=angle, slant=slant, **kw) for s in strokes) + '"/>'


KHA = [[(20, H), ('C', 50, 102, 44, 60, 4, 60), ('C', 20, 46, 36, 8, 68, 12)], [(100, 64), ('C', 84, 86, 50, 78, 52, 46), ('C', 54, 14, 86, 16, 100, 40)], [(100, H), ('L', 100, 0)]]


U = [[(96, -8), ('C', 62, -12, 62, -50, 94, -48), ('C', 108, -46, 116, -38, 122, -26)]]


DA = [[(36, H), ('L', 36, 86), ('C', -2, 92, -4, 34, 26, 34), ('C', 42, 34, 50, 46, 46, 58)], [(24, 36), ('C', 36, 28, 46, 14, 58, -6)]]


BHA = [[(0, 90), ('C', 2, 114, 36, 112, 32, 82), ('L', 32, 48), ('C', 30, 22, -2, 26, 4, 44), ('C', 10, 56, 44, 46, 88, 46)], [(88, H), ('L', 88, 0)]]


RA = [[(28, H), ('C', 62, 104, 58, 56, 4, 58)], [(4, 58), ('C', 20, 50, 36, 26, 58, -4)]]


RA2 = [[(-8, 84), ('C', 12, 88, 40, 84, 66, 88)]]


O = [[(0, H), ('L', 0, 0)], [(2, H), ('C', 0, 150, -26, 166, -58, 154)]]


def bar(x1, x2, colour, y=H, nib=24, a=.2, b=.2): return put([[(x1, y-3), ('C', x1+(x2-x1)*.3, y+5, x1+(x2-x1)*.7, y-1, x2, y+4)]], colour=colour, nib=nib, angle=62, slant=0, taper=(a, b))


def hindi(ink=DEEP, accent=TAX, gold=GOLD):
    x, out = 0, put(KHA, 0, colour=ink) + put(U, 0, colour=ink) + put(DA, 138, colour=ink) + bar(-22, 212, ink)
    t = 268
    out += put([[(0, H), ('L', 0, 0)]], t+34, colour=accent) + put([[(0, H-2), ('C', 24, H+6, 54, H-4, 88, H+4)]], t-10, colour=accent, nib=26, angle=62, slant=0, taper=(.3, .3))
    out += ''.join(put(LETTERS[c][0], t+xx, k=.78, colour=accent, nib=25, slant=.1) for c, xx in (('a', 74), ('x', 146)))
    b = 510
    out += put(BHA, b, colour=ink) + put(RA, b+142, colour=gold) + put(RA2, b+142, colour=gold, nib=20, angle=62, slant=0, taper=(.4, .4)) + put(O, b+246, colour=ink) + bar(b+58, b+122, ink, a=.5, b=1) + bar(b+118, b+222, gold, a=1, b=1) + bar(b+216, b+276, ink, a=1, b=.3)
    return out, (-40, -190, 846, 262)


def mono(spec, at, colour, w, k=1, slant=0, rot=0):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = [(k*(a+slant*b), -k*b) for a, b in line(spec)]
    return f'<path fill="none" stroke="{colour}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" d="M' + 'L'.join(f'{at[0]+x*c-y*s:.1f} {at[1]+x*s+y*c:.1f}' for x, y in pts) + '"/>'


CAP = {'K': [[(4, 100), ('L', 4, 0)], [(56, 98), ('L', 6, 46)], [(22, 60), ('L', 60, 0)]], 'H': [[(4, 100), ('L', 4, 0)], [(56, 101), ('L', 56, -1)], [(4, 52), ('L', 56, 50)]], 'U': [[(4, 100), ('L', 4, 34), ('C', 4, -12, 56, -12, 56, 34), ('L', 56, 101)]],
 'D': [[(6, 100), ('L', 6, 0)], [(0, 99), ('C', 78, 104, 78, -4, 2, 0)]], 'T': [[(0, 98), ('L', 62, 101)], [(31, 99), ('L', 30, 0)]], 'A': [[(0, 0), ('L', 30, 102), ('L', 61, -2)], [(12, 36), ('L', 50, 37)]], 'X': [[(2, 100), ('L', 60, 0)], [(59, 101), ('L', 0, -1)]],
 'B': [[(5, 100), ('L', 5, 0)], [(1, 99), ('C', 66, 104, 62, 50, 8, 53)], [(8, 53), ('C', 78, 54, 72, -6, 1, 0)]], 'R': [[(5, 100), ('L', 5, 0)], [(1, 99), ('C', 70, 104, 66, 46, 8, 50)], [(28, 50), ('L', 60, -1)]], 'O': [[(30, 101), ('C', -8, 101, -8, -1, 30, -1), ('C', 68, -1, 68, 101, 30, 101)]]}


def rupee_d(): 
    s = lambda spec, **k: sweep(spec, slant=.05, **{'nib': 31, 'angle': 42, **k})
    return s([(-24, 164), ('C', 0, 176, 50, 168, 136, 174)], angle=58, nib=30, taper=(.35, .3)) + s([(-14, 120), ('C', 12, 127, 54, 120, 122, 126)], angle=58, nib=27, taper=(.35, .3)) + s([(30, 168), ('C', 112, 172, 108, 74, 6, 76)]) + s([(6, 76), ('C', 30, 68, 46, 36, 66, 6)])


TICK = sweep([(67, 6), ('C', 86, 44, 116, 78, 172, 112)], nib=33, angle=12, taper=(.8, .12), slant=.05)


def poly(pts, close=False): return 'M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ('z' if close else '')


def rosette(cx, cy, rx, ry, n, amp, phases, c, w):
    return ''.join(f'<path fill="none" stroke="{c}" stroke-width="{w}" d="{poly([(cx+rx*(1+amp*math.cos(n*t+f*2*PI/phases))*math.cos(t), cy+ry*(1+amp*math.cos(n*t+f*2*PI/phases))*math.sin(t)) for t in (i*2*PI/720 for i in range(721))])}"/>' for f in range(phases))


def braid(x1, y1, x2, y2, c, w=1.1, amp=5.2, wave=17, strands=3):
    L = math.dist((x1, y1), (x2, y2)); ux, uy = (x2-x1)/L, (y2-y1)/L; waves = round(L/wave)
    return ''.join(f'<path fill="none" stroke="{c}" stroke-width="{w}" d="{poly([(x1+ux*L*i/400-uy*amp*math.sin(2*PI*(waves*i/400+f/strands)), y1+uy*L*i/400+ux*amp*math.sin(2*PI*(waves*i/400+f/strands))) for i in range(401)])}"/>' for f in range(strands))


def pen_(x, y, rot, k, body, nib='#e0a63a', dark='#7a5410'):
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({k})"><path d="M0 0C26 -7 46 -25 84 -27L84 27C46 25 26 7 0 0z" fill="{nib}"/><path d="M4 0H58" stroke="{dark}" stroke-width="3"/><circle cx="60" r="6" fill="{dark}"/><path d="M82 -28h16v56h-16z" fill="#b9842a"/><path d="M96 -29H220C246 -29 256 -16 256 0S246 29 220 29H96z" fill="{body}"/><path d="M110 -16H214" stroke="#ffffff5c" stroke-width="6" stroke-linecap="round"/></g>'


def fit(f, cx, cy, w, h=1e9, **k):
    body, (x, y, bw, bh) = f(**k); s = min(w/bw, h/bh); return f'<g transform="translate({cx-(x+bw/2)*s:.1f} {cy-(y+bh/2)*s:.1f}) scale({s:.4f})">{body}</g>'


def paper_(w, h, pitch, r, paper, uid, shadow=True):
    nx, ny = round(w/pitch), round(h/pitch); dots = ''.join(f'<circle cx="{i*w/nx:.2f}" cy="{y}" r="{r}"/>' for i in range(nx+1) for y in (0, h)) + ''.join(f'<circle cx="{x}" cy="{i*h/ny:.2f}" r="{r}"/>' for i in range(ny+1) for x in (0, w))
    return f'<defs><mask id="{uid}"><rect width="{w}" height="{h}" fill="white"/><g fill="black">{dots}</g></mask></defs><g{" filter=" + chr(34) + "drop-shadow(0 5px 7px #00000038)" + chr(34) if shadow else ""}><rect width="{w}" height="{h}" fill="{paper}" mask="url(#{uid})"/></g>'


def watermark(c, w=440, h=528, dx=58, dy=46):
    """Faint marks in the paper: a rupee with a tick, and a little return form, in turn."""
    form_ = f'<g transform="translate(-9 -12)"><path d="M0 0h13l6 6v18H0z M13 0v6h6" fill="none" stroke="{c}" stroke-width="1.7"/><path d="M4 11h11M4 15h11M4 19h7" stroke="{c}" stroke-width="1.5"/></g>'
    rupee = f'<g transform="translate(-10 11) scale(.125)"><path fill="{c}" d="{rupee_d()}"/><path fill="{c}" d="{TICK}"/></g>'
    out = ''
    for j in range(-1, h//dy+2):
        for i in range(-1, w//dx+2): out += f'<g transform="translate({i*dx+(j%2)*dx/2:.0f} {j*dy}) rotate(-16)">{(rupee, form_)[(i+j)%2]}</g>'
    return out


def master(size, c=GREEN, gold=GOLD, paper=PAPER, extra='', pen=True):
    W, H_, u = 440, 528, next(IDS)
    eng = ''.join(f'<path fill="none" stroke="{c}" stroke-width="{.55+.5*abs(math.sin(j*.31)):.2f}" opacity=".5" d="{poly([(50+i*340/120, 122+j*5.1+2.6*math.sin(i/120*2*PI*3+j*.55)) for i in range(121)])}"/>' for j in range(53))
    mark = watermark(c)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="-14 -12 468 558" width="{size}">{paper_(W, H_, 22, 7.4, paper, f'm{u}')}<clipPath id="w{u}"><path clip-rule="evenodd" d="M0 0H{W}V{H_}H0zM50 50V396H390V50z"/></clipPath><clipPath id="d{u}"><circle cx="220" cy="254" r="106"/></clipPath><g mask="url(#m{u})"><g clip-path="url(#w{u})" opacity=".11">{mark}</g></g>
<rect x="27" y="27" width="386" height="474" fill="none" stroke="{c}" stroke-width="3.4"/><rect x="45" y="45" width="350" height="438" fill="none" stroke="{c}" stroke-width="1.8"/>
{braid(36, 36, 404, 36, c)}{braid(404, 36, 404, 492, c)}{braid(404, 492, 36, 492, c)}{braid(36, 492, 36, 36, c)}{''.join(f'<rect x="{x-9}" y="{y-9}" width="18" height="18" fill="{c}"/><circle cx="{x}" cy="{y}" r="4" fill="{paper}"/>' for x in (36, 404) for y in (36, 492))}
<rect x="50" y="50" width="340" height="62" fill="{c}"/>{fit(hindi, 220, 78, 250, 62, ink=paper, accent=paper, gold=gold)}
<clipPath id="c{u}"><rect x="50" y="118" width="340" height="272"/></clipPath><g clip-path="url(#c{u})">{eng}</g>
<ellipse cx="220" cy="254" rx="139" ry="139" fill="{paper}"/>{rosette(220, 254, 125, 125, 24, .075, 6, c, .85)}{rosette(220, 254, 125, 125, 24, .035, 4, c, .7)}<circle cx="220" cy="254" r="136.5" fill="none" stroke="{c}" stroke-width="2.6"/><circle cx="220" cy="254" r="112" fill="{paper}" stroke="{c}" stroke-width="2.2"/><circle cx="220" cy="254" r="106.5" fill="none" stroke="{c}" stroke-width=".9"/>
<g clip-path="url(#d{u})" opacity=".14"><g transform="rotate(8 220 254)">{mark}</g></g><g transform="translate(153 317) scale(.755)"><path fill="{c}" d="{rupee_d()}"/><path fill="{gold}" d="{TICK}"/></g>{pen_(286.5, 232, -42, .5, NAVY) if pen else ''}
<path d="M50 396H390" stroke="{c}" stroke-width="2.4"/>{fit(wordmark, 222, 437, 318, 74, ink=c, accent=NAVY)}{extra}</svg>'''


CAP.update({'F': [[(5, 100), ('L', 5, 0)], [(4, 99), ('L', 56, 100)], [(5, 54), ('L', 44, 54)]], 'I': [[(30, 100), ('L', 30, 0)]], 'L': [[(6, 100), ('L', 6, 1), ('L', 56, 0)]], 'E': [[(56, 100), ('L', 5, 99), ('L', 5, 0), ('L', 57, 1)], [(5, 52), ('L', 46, 53)]],
 '2': [[(4, 78), ('C', 8, 110, 58, 110, 56, 74), ('C', 54, 44, 8, 26, 2, 0), ('L', 60, 0)]], '7': [[(0, 100), ('L', 58, 100), ('C', 40, 66, 26, 34, 20, 0)]], '0': CAP['O']})
CAP.update({'Y': [[(2, 100), ('L', 30, 52), ('L', 59, 101)], [(30, 52), ('L', 29, 0)]], 'M': [[(0, 0), ('L', 6, 100), ('L', 30, 40), ('L', 55, 101), ('L', 61, 0)]]})


def caps(text, cx, y, k, colour, w, gap=74):
    x = cx - (len(text)*gap - 14)*k/2; return ''.join(''.join(mono(st, (x+i*gap*k, y), colour, w, k=k) for st in CAP[ch]) for i, ch in enumerate(text) if ch != ' ')


def round_caps(text, cx, cy, r, start, end, k, colour, w):
    out = ''
    for i, ch in enumerate(text):
        a = start + (end-start)*i/(len(text)-1); t = math.radians(a)
        if ch != ' ': out += f'<g transform="translate({cx+r*math.cos(t):.1f} {cy+r*math.sin(t):.1f}) rotate({a+90:.1f})">' + ''.join(mono(st, (-30*k, 50*k), colour, w, k=k) for st in CAP[ch]) + '</g>'
    return out


def postmark(cx=334, cy=196, r=88, ink='#1b2c44', rot=-14):
    waves = ''.join(f'<path fill="none" stroke="{ink}" stroke-width="4.2" d="{poly([(cx-r-4-i*2.05, cy-44+j*22+6*math.sin(i*.145)) for i in range(112)])}"/>' for j in range(5))
    ring = ''.join(f'<circle cx="{cx}" cy="{cy}" r="{q}" fill="none" stroke="{ink}" stroke-width="{w}"/>' for q, w in ((r, 5), (r-32, 2.6)))
    return f'<g opacity=".84" transform="rotate({rot} {cx} {cy})">{waves}{ring}{round_caps("KHUD TAX BHARO", cx, cy, r-16, 198, 522-32, .17, ink, 3.6)}{caps("FILED", cx, cy-5, .235, ink, 4.6)}{caps("BY ME", cx, cy+27, .2, ink, 4.2)}</g>'


def small(size, c=GREEN, gold=AMBER, paper='#ffffff', n=8):
    """The stamp for small places: one colour right up to the punched edge, so it shows on white and on dark."""
    line_ = f'<rect x="25" y="25" width="174" height="174" rx="3" fill="none" stroke="{paper}" stroke-width="3.5" opacity=".9"/>' if size >= 60 else ''
    k, x, y = (.72, 62, 176) if size >= 60 else (.86, 50, 186)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 224 224" width="{size:g}" height="{size:g}">{paper_(224, 224, 224/n, 224/n*.3, c, f"q{next(IDS)}", False)}{line_}<g transform="translate({x} {y}) scale({k})"><path fill="{paper}" d="{rupee_d()}"/><path fill="{gold}" d="{TICK}"/></g></svg>'


def logo(width=None, **k):
    body, (x, y, w, h) = wordmark(**k)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {w:.0f} {h}"{f' width="{width}"' if width else ""}>{body}</svg>'


# ---- the stamp paper behind the whole app. Points are whole numbers in a drawing ten times the size, so the files stay small.
def trace(pts):
    pts = [(round(x*10), round(y*10)) for x, y in pts]
    return f'M{pts[0][0]} {pts[0][1]}l' + ' '.join(f'{b[0]-a[0]} {b[1]-a[1]}' for a, b in zip(pts, pts[1:])).replace(' -', '-')


def sheet(w, h, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w*10} {h*10}">{body}</svg>'


def waves(c=GREEN, opacity=.15, w=240, rows=6, gap=11):
    """A tile of fine wavy lines, as printed on a cheque."""
    d = ''.join(trace([(x, gap*j + gap/2 + 3.1*math.sin(x/w*4*PI + j*2*PI/rows)) for x in range(0, w+1, 6)]) for j in range(rows))
    return sheet(w, gap*rows, f'<path fill="none" stroke="{c}" stroke-opacity="{opacity}" stroke-width="9" d="{d}"/>')


INKS = GREEN, '#0e6a86', '#4a4f9f', '#a8346b', '#d08a1c'      # green, peacock, indigo, rani, marigold: the same as in ui/theme.css


def frame(c=GREEN, paper=PAPER, side=136, edge=34, wave=17):
    """The woven border of the stamp, cut for border-image: four corners, and sides that repeat after whole waves. Each of its three threads has its own ink."""
    def strand(k, f):
        pts = [(x, edge/2 + 6*math.sin(2*PI*(x/wave + f/3))) for x in (edge/2 + i*1.4167 for i in range(73))]
        return trace([(side-y, x) if k == 1 else (x, side-y) if k == 2 else (y, x) if k == 3 else (x, y) for x, y in pts])
    woven = ''.join(f'<path stroke="{ink}" stroke-width="13" d="{"".join(strand(k, f) for k in range(4))}"/>' for f, ink in enumerate((INKS[4], INKS[1], c)))
    corner = ''.join(f'<path fill="{c}" d="M{x} {y}h320v320h-320z"/><circle cx="{x+160}" cy="{y+160}" r="60" fill="{paper}"/>' for x in (10, side*10-330) for y in (10, side*10-330))
    return sheet(side, side, f'<g fill="none"><path stroke="{c}" stroke-width="30" d="M15 15h{side*10-30}v{side*10-30}h-{side*10-30}z"/><path stroke="{c}" stroke-width="16" d="M310 310h{side*10-620}v{side*10-620}h-{side*10-620}z"/>{woven}</g>{corner}')


def ring(size=600, petals=30, amp=.14, turns=4):
    """One engraved ring of a banknote, its ink changing from side to side. The page lays two over each other and turns them opposite ways."""
    r, n = size/2, petals*16
    d = trace([(r + r*.86*(1+amp*math.cos(petals*t))*math.cos(t), r + r*.86*(1+amp*math.cos(petals*t))*math.sin(t)) for t in (k*2*PI/n for k in range(n+1))])
    stops = ''.join(f'<stop offset="{k/4:g}" stop-color="{ink}"/>' for k, ink in enumerate(INKS))
    return sheet(size, size, f'<linearGradient id="i" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{size*10}" y2="{size*7}">{stops}</linearGradient><g fill="none" stroke="url(#i)" stroke-width="11"><path id="r" d="{d}z"/>' + ''.join(f'<use href="#r" transform="rotate({360/petals/turns*k:.3f} {size*5} {size*5})"/>' for k in range(1, turns)) + '</g>')


def picture(html, size, clear=False):
    """A web page of this size -> a PIL image, drawn at twice the size and scaled down."""
    from PIL import Image
    names = ('msedge', 'chrome', 'google-chrome', 'chromium', r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Google\Chrome\Application\chrome.exe',
             '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    browser = next((shutil.which(b) or b for b in names if shutil.which(b) or Path(b).exists()), None)
    if not browser:
        raise SystemExit('Edge or Chrome is needed to draw the pictures.')
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        page, shot = Path(folder) / 'page.html', Path(folder) / 'shot.png'
        page.write_text(f'<!doctype html><meta charset="utf-8"><style>*{{margin:0;box-sizing:border-box}}body{{width:{size[0]}px;height:{size[1]}px;overflow:hidden}}</style>{html}', encoding='utf-8')
        subprocess.run([browser, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=2', f'--window-size={size[0]},{size[1]}', f'--user-data-dir={folder}/profile',
                        *(['--default-background-color=00000000'] if clear else []), f'--screenshot={shot}', page.as_uri()], check=True, capture_output=True, timeout=90)
        return Image.open(io.BytesIO(shot.read_bytes())).resize(size, Image.LANCZOS)


COVER = """<div style="position:relative;width:1280px;height:640px;overflow:hidden;color:#15302a;background:#e4eee8 url('{waves}')">
<div style="position:absolute;inset:26px;overflow:hidden;border:34px solid;border-image:url('{frame}') 34 round;background:#fcfefb"><img src="{ring}" style="position:absolute;right:-158px;top:-76px;width:700px;opacity:.5"><img src="{ring}" style="position:absolute;right:-158px;top:-76px;width:700px;opacity:.5;transform:rotate(1.5deg) scaleX(-1)"></div>
<div style="position:absolute;left:104px;top:104px">{logo}</div>
<h1 style="position:absolute;left:108px;top:266px;font:600 72px/1.1 'Sitka Heading','Iowan Old Style',Georgia,serif;letter-spacing:-.02em;color:#123f34">Do your own<br>income-tax return</h1>
<p style="position:absolute;left:110px;top:450px;font:400 31px/1.4 'Segoe UI Variable Text','Segoe UI',sans-serif;color:#45605a">Free and private. No account.<br>Your figures stay on your device.</p>
<div style="position:absolute;right:108px;top:78px;transform:rotate(3deg)">{stamp}</div></div>"""


def main():
    def write(path, text):
        (ROOT / path).write_text(text + '\n', encoding='utf-8', newline='\n'); print(path, (ROOT / path).stat().st_size // 1024, 'KB')
    write('ui/favicon.svg', small(59, n=7).replace(' width="59" height="59"', ''))
    write('ui/logo.svg', logo())
    write('ui/paper-waves.svg', waves())
    write('ui/paper-frame.svg', frame())
    write('ui/paper-ring.svg', ring())
    filed = picture(f'<div style="padding:8px">{master(584, extra=postmark(), pen=False)}</div>', (600, 712), clear=True)
    filed.putalpha(filed.getchannel('A').point(lambda a: 0 if a < 40 else a))      # no shadow in the file: it would be a grey box in a chat. The app draws its own.
    filed = filed.quantize(160, method=2)
    table = bytearray(filed.palette.palette)      # fewer colours must not tint what is see-through
    table[3::4] = bytes(0 if a < 12 else 255 if a > 243 else a for a in table[3::4])
    filed.putpalette(bytes(table), 'RGBA')
    filed.save(ROOT / 'ui/filed-stamp.png', optimize=True)
    address = lambda drawing: 'data:image/svg+xml,' + quote(drawing)
    cover = picture(COVER.format(logo=logo(470), stamp=master(400), waves=address(waves()), frame=address(frame()), ring=address(ring())), (1280, 640)).convert('RGB')
    cover.save(ROOT / 'docs/images/cover.jpg', quality=90, optimize=True, progressive=True)
    for f in ('ui/filed-stamp.png', 'docs/images/cover.jpg'): print(f, (ROOT / f).stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    main()
