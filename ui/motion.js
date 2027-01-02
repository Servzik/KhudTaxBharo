'use strict';
// Motion. It answers something the person did, or shows what changed: a coin flies from the box to the tax slip, a figure rolls to
// its new value, a step is ticked. Nothing keeps moving by itself, which makes some people dizzy: the rings rest until the mouse is
// over them, and a step's picture plays and then rests.
// A device that asks for less motion gets none. Nothing waits for it. The real figure is always in the page, so a screen reader never hears the numbers in between.
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const still = () => calm.matches;
const RINGS = '<span class="rings" aria-hidden="true"><i></i><i></i><i></i><i></i></span>';

// ---------------------------------------------------------------- the rings: ink that catches the light
// Each value follows its target like a soft spring: it starts gently, never overshoots and comes to rest. Then nothing runs.
// The light is quick to follow the mouse. The turning is slow and small, a few degrees, so a fast mouse never makes it whirl.
const light = { turn: [0, 0, 0], on: [0, 0, 0], x: [50, 0, 50], y: [50, 0, 50] };      // where it is, how fast it goes, where it is going
let lightFrame = 0, lightThen = 0;
function shine() {
  for (const rings of document.querySelectorAll('.rings')) {
    rings.style.setProperty('--turn', light.turn[0].toFixed(3) + 'deg');
    rings.style.setProperty('--light', light.on[0].toFixed(3));
    rings.style.setProperty('--x', light.x[0].toFixed(2) + '%');
    rings.style.setProperty('--y', light.y[0].toFixed(2) + '%');
  }
}
function follow(now) {
  const dt = Math.min(.034, Math.max(0, now - lightThen) / 1000);      // a frame can carry the same time as the last one, or an earlier one
  let moving = false;
  lightThen = now;
  for (const [name, v] of Object.entries(light)) {
    const pull = name === 'turn' ? 3.6 : 7;
    v[1] += (pull * pull * (v[2] - v[0]) - 2 * pull * v[1]) * dt;
    if (name === 'turn') v[1] = Math.max(-9, Math.min(9, v[1]));      // degrees a second, however fast the mouse is
    v[0] += v[1] * dt;
    if (Math.abs(v[2] - v[0]) > .004 || Math.abs(v[1]) > .01) moving = true; else { v[0] = v[2]; v[1] = 0; }
  }
  shine();
  lightFrame = moving ? requestAnimationFrame(follow) : 0;
}
function towards(target) {
  if (still()) return;
  for (const k of Object.keys(target)) light[k][2] = target[k];
  if (!lightFrame) { lightThen = performance.now(); lightFrame = requestAnimationFrame(follow); }
}
let lit = null;      // the card the mouse is over
document.addEventListener('pointermove', e => {
  if (e.pointerType === 'touch') return;
  const card = e.target.closest?.('.hero-in,.result-hero'), rings = card?.querySelector('.rings');
  if (!rings?.offsetParent) { if (lit) { lit = null; towards({ on: 0 }); } return; }
  const c = card.getBoundingClientRect(), r = rings.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 100, y = (e.clientY - r.top) / r.height * 100;
  if (lit !== card && light.on[0] < .02) { light.x[0] = x; light.y[0] = y; }      // it lights up where the mouse came in
  lit = card;
  towards({ on: 1, x, y, turn: ((e.clientX - c.left) / c.width - .5) * 13 + ((e.clientY - c.top) / c.height - .5) * 5 });
}, { passive: true });
document.documentElement.addEventListener('pointerleave', () => { lit = null; towards({ on: 0 }); });
// A phone has no mouse, so there the rings answer the scrolling.
if (matchMedia('(hover: none)').matches === true) window.addEventListener('scroll', () => {
  const r = document.querySelector('.rings')?.getBoundingClientRect();
  if (r && r.bottom > 0 && r.top < innerHeight) towards({ turn: ((r.top + r.height / 2) / innerHeight - .5) * 13 });
}, { passive: true });

// ---------------------------------------------------------------- figures that roll to their new value
let shownFigures = {};
function roll(el, from, to, time, wait) {
  const ink = getComputedStyle(el).color, began = performance.now() + wait;
  el.style.setProperty('--figure', ink);
  el.dataset.show = signed(from);
  el.classList.add('rolling');      // the true figure stays in the page, out of sight, until the rolling one reaches it
  const step = now => {
    if (!el.isConnected) return;
    const t = Math.min(1, Math.max(0, (now - began) / time));
    if (t < 1) { el.dataset.show = signed(Math.round(from + (to - from) * (1 - (1 - t) ** 3))); requestAnimationFrame(step); return; }
    el.classList.remove('rolling');
    delete el.dataset.show;
  };
  requestAnimationFrame(step);
}
function rollFigures(root = document, wait = 0) {
  let changed = false;
  for (const el of root.querySelectorAll('[data-roll]')) {
    const key = el.dataset.roll, to = Number(el.dataset.to), from = shownFigures[key];
    shownFigures[key] = to;
    if (from === undefined || from === to) continue;
    changed = true;
    if (!still() && el.offsetParent) roll(el, from, to, key === 'result' ? 1100 : 600, wait);
  }
  return changed;
}

// ---------------------------------------------------------------- a coin from the box to the slip
const COIN = '<svg viewBox="0 0 40 40"><circle cx="20" cy="20" r="18" fill="#f2c46d" stroke="#c99a3a" stroke-width="2.5"/><circle cx="20" cy="20" r="13" fill="none" stroke="#c99a3a" stroke-width="1.3"/><path d="M14 12h12M14 17h12M17 12c9 0 9 9 0 9h-2l8 8" fill="none" stroke="#8a6418" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
function flyCoin(from, to) {
  if (still() || !from || !to?.offsetParent) return;
  const a = from.getBoundingClientRect(), b = to.getBoundingClientRect(), x0 = a.left + 20, y0 = a.top + a.height / 2, x1 = b.left + b.width / 2, y1 = b.top + b.height / 2;
  if (y1 < 0 || y1 > innerHeight || y0 < 0 || y0 > innerHeight) return;
  const coin = document.createElement('div'), peak = Math.min(y0, y1) - 90, frames = [];
  coin.className = 'coin';
  coin.setAttribute('aria-hidden', 'true');
  coin.innerHTML = COIN;
  for (let i = 0; i <= 14; i++) {
    const t = i / 14, u = 1 - t, x = u * u * x0 + 2 * u * t * (x0 + x1) / 2 + t * t * x1, y = u * u * y0 + 2 * u * t * peak + t * t * y1;
    frames.push({ transform: `translate(${x - 16}px,${y - 16}px) rotateY(${Math.round(t * 900)}deg) scale(${1 - .35 * t})`, opacity: i === 0 || i === 14 ? 0 : 1 });
  }
  document.body.append(coin);
  coin.animate(frames, { duration: 620, easing: 'cubic-bezier(.4,.1,.6,1)' }).finished.finally(() => coin.remove());
}
// The figures were worked out again while typing.
function answered(box) {
  const total = [...document.querySelectorAll('.slip-side .total dd,.running strong')].find(x => x.offsetParent);
  const before = shownFigures[total?.dataset.roll];
  if (total && before !== undefined && before !== Number(total.dataset.to)) flyCoin(box?.closest('.amount-input'), total);
  if (rollFigures(document, 430)) playAgain(document.querySelector('.step-hero .scene'));
}
document.addEventListener('change', e => {
  const choice = e.target.closest('.choice,.source-choice,.fstep,.pf-row');
  if (choice && e.target.checked && !still()) e.target.animate([{ transform: 'scale(.6)' }, { transform: 'scale(1.25)' }, { transform: 'scale(1)' }], { duration: 260, easing: 'ease-out' });
});

// ---------------------------------------------------------------- after filing: the stamp comes down, and marigold petals fall
function petals() {
  if (still()) return;
  const inks = ['#f2a922', '#e8792b', '#f2c46d', '#a8346b'];
  for (let i = 0; i < 34; i++) {
    const petal = document.createElement('div'), x = Math.random() * innerWidth, sway = (Math.random() - .5) * 180, turn = (Math.random() - .5) * 900;
    petal.className = 'petal';
    petal.setAttribute('aria-hidden', 'true');
    petal.style.background = inks[i % inks.length];
    document.body.append(petal);
    petal.animate([{ transform: `translate(${x}px,-40px) rotate(0deg)`, opacity: 1 }, { transform: `translate(${x + sway}px,${innerHeight * .55}px) rotate(${turn * .6}deg) rotateX(160deg)`, opacity: 1, offset: .6 }, { transform: `translate(${x + sway * .4}px,${innerHeight + 40}px) rotate(${turn}deg) rotateX(320deg)`, opacity: .9 }],
      { duration: 2600 + Math.random() * 2200, delay: 350 + Math.random() * 900, easing: 'cubic-bezier(.3,.2,.7,1)', fill: 'both' }).finished.finally(() => petal.remove());
  }
}

// ---------------------------------------------------------------- after each drawing of the page
// Anything out of sight rests, which saves the battery. A picture plays again when it comes back, or when it is pointed at.
function playAgain(picture) {
  if (!picture || still()) return;
  picture.classList.add('again');
  picture.getBoundingClientRect();      // without this the browser never sees it stop
  picture.classList.remove('again');
}
const watcher = typeof IntersectionObserver === 'function' ? new IntersectionObserver(list => list.forEach(x => {
  const back = x.isIntersecting && x.target.classList.contains('resting');
  x.target.classList.toggle('resting', !x.isIntersecting);
  if (back && x.target.matches('.scene')) playAgain(x.target);
})) : null;
document.addEventListener('pointerover', e => {
  const card = e.target.closest?.('.way li,.step-hero');
  if (card && !card.contains(e.relatedTarget)) playAgain(card.querySelector('.scene'));
});
let was = { id: '', place: '', done: new Set(), ticks: new Set(), stamp: null, bars: {} };
function enliven() {
  document.querySelectorAll('.scene').forEach(x => watcher?.observe(x));
  shine();      // the page is drawn again on every answer, and the rings stay as they were
  if (!state?.data) return;
  const id = state.data.profile.id, same = was.id === id, place = `${id} ${screen} ${screen === 'questions' ? question : ''}`, arriving = place !== was.place;
  const done = new Set(state.data.guide.completed), ticks = new Set(doneSteps()), stamp = !!document.querySelector('.stamp-card');
  document.body.dataset.tone = screen === 'questions' ? state.guide.steps.indexOf(question) % 4 : screen === 'result' ? 0 : screen === 'file' ? 1 : screen === 'check' ? 2 : '';
  document.body.classList.toggle('arriving', arriving && !!was.place);
  if (!same) shownFigures = {};
  if (arriving && screen === 'result') shownFigures.result = 0;
  rollFigures(document, arriving ? 200 : 0);
  if (same) {
    for (const k of done) if (!was.done.has(k)) document.querySelector(`.rail [data-key="${k}"] .tick`)?.classList.add('just');
    for (const k of ticks) if (!was.ticks.has(k)) document.querySelector(`[data-step="${CSS.escape(k)}"]`)?.closest('.fstep').classList.add('just');
    if (screen === 'file' && !arriving && stamp && !was.stamp && !still()) {
      const card = document.querySelector('.stamp-card');
      card.classList.add('just');
      setTimeout(() => card.scrollIntoView({ block: 'center', behavior: 'smooth' }), 60);      // after the page has gone back to where it was
      petals();
    }
  }
  const bars = {};
  document.querySelectorAll('.progress-track i,.steps-progress i').forEach((bar, i) => {
    const key = place + i, before = was.bars[key];
    bars[key] = bar.style.width;
    if (before !== undefined && before !== bar.style.width && !still()) bar.animate([{ width: before }, { width: bar.style.width }], { duration: 500, easing: 'ease-out' });
  });
  was = { id, place, done, ticks, stamp, bars };
}
enliven();
