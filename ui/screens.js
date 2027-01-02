'use strict';
// Screens and navigation: welcome, home, the step list, the live tax slip and saving a draft.
// Questions, the estimate and the filing guide are written in guided.js; all tax is worked out in Python.
screen = 'home';

const ICONS = {
  home: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
  sources: '<path d="M8 6h13M8 12h13M8 18h13"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>',
  freelance: '<rect x="4" y="5" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>',
  business: '<path d="M4 9l1.5-5h13L20 9"/><path d="M4 9a2.7 2.7 0 0 0 5.3 0 2.7 2.7 0 0 0 5.4 0 2.7 2.7 0 0 0 5.3 0"/><path d="M5 11v9h14v-9"/><path d="M10 20v-5h4v5"/>',
  salary: '<rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/><path d="M3 13h18"/>',
  india: '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-6"/><path d="M16 8h4v4"/>',
  foreign: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
  assets: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="12" cy="12" r="3.5"/><path d="M12 7.5v1M12 15.5v1M16.5 12h-1M8.5 12h-1"/>',
  interest: '<path d="M3 10l9-6 9 6"/><path d="M5 10v8M9 10v8M15 10v8M19 10v8"/><path d="M3 20h18"/>',
  crypto: '<circle cx="12" cy="12" r="9"/><path d="M10 7.5v9M13 7.5v9M8.5 8.5h5a1.8 1.8 0 0 1 0 3.5h-4 4.5a2 2 0 0 1 0 3.8H8.5"/>',
  trading: '<path d="M7 4v16M17 4v16"/><rect x="5" y="8" width="4" height="7" rx="1"/><rect x="15" y="6" width="4" height="9" rx="1"/>',
  losses: '<path d="M3 3v18h18"/><path d="M7 8l4 4 3-3 6 6"/><path d="M16 15h4v-4"/>',
  payments: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6"/>',
  deductions: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
  sales: '<path d="M4 20V9l8-5 8 5v11"/><path d="M9 20v-6h6v6"/><path d="M16 4l4 0 0 4"/><path d="M20 4l-5 5"/>',
  property: '<path d="M3 11l9-7 9 7"/><path d="M5 10v10h14V10"/><circle cx="12" cy="14" r="2"/><path d="M12 16v3"/>',
  other: '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
  finish: '<path d="M5 21V4"/><path d="M5 4h11l-2 4 2 4H5"/>',
  result: '<rect x="5" y="2.5" width="14" height="19" rx="2"/><rect x="8" y="5.5" width="8" height="4" rx="1"/><path d="M8.5 13h.01M12 13h.01M15.5 13h.01M8.5 16.5h.01M12 16.5h.01M15.5 16.5h.01"/>',
  file: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M9 15l2 2 4-4"/>',
  doc: '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6"/><path d="M12 18v-6M9.5 14.5L12 12l2.5 2.5"/>',
  rules: '<path d="M12 4v16M7 20h10M5 8h14"/><path d="M5 8l-3 6a3 3 0 0 0 6 0zM19 8l-3 6a3 3 0 0 0 6 0z"/>',
  told: '<path d="M4 4h16v12h-7l-5 4v-4H4z"/><path d="M8.5 10l2.5 2.5 4.5-5"/>',
  heart: '<path d="M12 20S4 15.3 4 9.7A4.2 4.2 0 0 1 12 7.6 4.2 4.2 0 0 1 20 9.7C20 15.3 12 20 12 20z"/>',
  person: '<circle cx="12" cy="8" r="4"/><path d="M4.5 20.5c.8-4 3.8-6 7.5-6s6.7 2 7.5 6"/>',
  code: '<path d="M8 7l-5 5 5 5M16 7l5 5-5 5M13.5 4.5l-3 15"/>',
  licence: '<circle cx="12" cy="9" r="5.5"/><path d="M8.7 13.6L7.5 21l4.5-2.6 4.5 2.6-1.2-7.4"/><path d="M10 9l1.5 1.5L14.2 7.7"/>',
  lock: '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
  spark: '<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5L18 18M18 6l-2.5 2.5M8.5 15.5L6 18"/>',
  returns: '<path d="M4 7h16M4 12h16M4 17h10"/>',
  check: '<path d="M5 12l4 4 10-10"/>',
  arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
};
function ic(name, cls = '') {
  return `<svg class="ic ${cls}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${ICONS[name] || ICONS.other}</svg>`;
}

// ---------------------------------------------------------------- a return that is not saved yet
// People can answer everything first. The draft lives only in this page until they choose a passphrase.
const draftStarted = () => isDraft() && state.data.guide.started;
const leaveDraft = () => !draftStarted() || confirm('Leave this return? It is not saved, so your answers will be lost.');

async function newDraft(period, sources = [], salary = '') {
  let p = await json('/api/preview', { method: 'POST', body: JSON.stringify({ profile: { id: DRAFT, name: 'My return', period: period || state.session.suggested, business_mode: 'none', foreign_assets: false, income_types: [] } }) });
  const step = async (name, extra) => { p = await json('/api/guided/apply', { method: 'POST', body: JSON.stringify({ data: p.data, step: name, values: {}, answers: {}, ...extra }) }); };
  if (sources.length) await step('sources', { sources });
  if (salary) await step('salary', { values: { salary } });
  for (const k of ['itr-steps-', 'itr-portal-']) try { localStorage.removeItem(k + DRAFT); } catch { /* private window */ }
  adopt(p);
  question = 'sources';
  screen = 'questions';
}

async function saveDraft(name) {
  const data = structuredClone(state.data);
  data.profile.name = String(name || '').trim() || 'My return';
  const saved = await json('/api/returns/save-draft', { method: 'POST', body: JSON.stringify(data) });
  for (const k of ['itr-steps-', 'itr-portal-']) try {   // ticks made on the filing screen come along
    const ticks = localStorage.getItem(k + DRAFT);
    if (ticks) localStorage.setItem(k + saved.data.profile.id, ticks);
    localStorage.removeItem(k + DRAFT);
  } catch { /* private window */ }
  if (state.seen?.id === DRAFT) state.seen.id = saved.data.profile.id;
  adopt(saved);
  await refreshReturns();
}

const newReturnDialog = openNewProfile;
openNewProfile = async function () {
  if (state.session.unlocked) return newReturnDialog();
  if (draftStarted() && !preferredPeriod) { screen = 'questions'; return; }
  if (!leaveDraft()) return;
  const period = preferredPeriod;
  preferredPeriod = null;
  await newDraft(period);
  render();
};

openVault = function () {
  const has = state.session.exists, saving = draftStarted();
  const title = saving ? 'Save your return' : has ? 'Open my returns' : 'Set a passphrase';
  const intro = has ? saving ? 'Enter your passphrase, and this return is added to the ones you have saved.' : 'Enter your passphrase. It opens all the returns you have saved.'
    : 'Your returns are locked with one passphrase that only you know. Every return you save on this device opens with it, so you need only one.';
  modal(title, `<p>${intro}</p><form id="vault-form">
   ${saving ? input('return_name', 'Name this return', 'My return', 'text', 'Useful if you also do a family member’s return.', 'required maxlength="80"') : ''}
   ${input('passphrase', 'Passphrase', '', 'password', has ? '' : 'At least 12 characters. Four unrelated words are easy to remember and hard to guess.', `required autocomplete="${has ? 'current-password' : 'new-password'}" minlength="${has ? 1 : 12}"`)}
   ${has ? '' : input('passphrase_confirm', 'Type it again', '', 'password', '', 'required autocomplete="new-password" minlength="12"')}
   <label class="check show-pass"><input type="checkbox" id="show-pass"><span>Show what I type</span></label>
   ${has ? '' : '<div class="gentle-note nudge"><strong>Write it down.</strong> Nobody can reset it, not even us. Without it the return cannot be opened.</div>'}
   <div class="form-actions"><button type="button" class="btn" data-action="close">Not now</button><button class="btn primary" type="submit">${saving ? 'Save my return' : has ? 'Open' : 'Set passphrase'}</button></div></form>
   ${has ? '' : '<details class="quiet-details"><summary>I have a backup from another computer or browser</summary><div class="field"><label for="restore-file">Backup file</label><input type="file" id="restore-file" accept=".vault"></div></details>'}`);
  dialog.querySelector('#vault-form').addEventListener('submit', vaultSubmit);
  dialog.querySelector('#restore-file')?.addEventListener('change', restoreBackup);
  setTimeout(() => dialog.querySelector('[name=return_name]')?.select(), 60);
  dialog.querySelector('#show-pass').addEventListener('change', e => dialog.querySelectorAll('[name^=passphrase]').forEach(i => { i.type = e.target.checked ? 'text' : 'password'; }));
};

vaultSubmit = async function (event) {
  event.preventDefault();
  await dialogTask(async () => {
    const f = new FormData(event.target), has = state.session.exists;
    if (!has && f.get('passphrase') !== f.get('passphrase_confirm')) throw Error('The two passphrases are not the same. Type them again.');
    if (draftStarted()) await saveQuestion();      // whatever is typed in the open question is saved too
    try { await json('/api/unlock', { method: 'POST', body: JSON.stringify({ passphrase: f.get('passphrase'), create: !has }) }); }
    catch (e) { if (has) { const box = dialog.querySelector('[name=passphrase]'); box.value = ''; setTimeout(() => box.focus(), 60); } throw /Could not unlock/.test(e.message) ? Error(has ? 'That passphrase does not open your returns. Check capital letters and spaces, then try again.' : 'Use at least 12 characters.') : e; }
    state.session.unlocked = true;
    state.session.exists = true;
    if (draftStarted()) {
      await saveDraft(f.get('return_name'));
      event.target.reset(); dialog.close(); render();
      notice('Saved on this device, locked with your passphrase.');
      return;
    }
    event.target.reset();
    await refreshReturns();
    dialog.close();
    if (state.returns.length) { screen = 'home'; await loadReturn(state.returns[0].id); } else { await openNewProfile(); render(); }
  });
};

manageReturns = function () {
  const open = state.session.unlocked, has = state.session.exists;
  modal('My returns', `${draftStarted() ? '<div class="next-question"><span><strong>The return you are working on is not saved.</strong> Save it first. Then you can start another one here.</span><button class="btn compact" data-action="vault">Save it</button></div>' : ''}
   ${open ? `<p class="muted">${state.returns.length ? 'One return for each person and year. Your one passphrase opens them all.' : 'You have no saved returns.'}</p><div class="record-list">${state.returns.map(p => `<div><span><strong>${esc(p.name)}</strong><small>${esc((state.session.years || []).find(y => y.id === p.period)?.year_line || p.period)}</small></span>${p.id === state.data.profile.id ? '<span class="tag green">Open now</span>' : `<button class="btn compact" data-guide="load" data-id="${esc(p.id)}">Open</button>`}</div>`).join('')}</div>
     ${isSample(state.data.profile.id) || isDraft() ? '' : `<p class="open-return">${esc(state.data.profile.name)}: <button class="text-button" data-guide="rename">Rename</button> <button class="text-button" data-guide="delete-return">Delete</button></p>`}
     <div class="form-actions"><button class="btn primary" data-action="new-profile">New return</button></div>
     <div class="gentle-note"><strong>Keep a backup.</strong> It is one locked file with all your returns. To use it on another computer or browser, choose <b>Save</b> or <b>My returns</b> there, then <b>I have a backup</b>, and enter the same passphrase.<br><button class="btn compact" data-action="backup">Download a backup</button></div>`
    : has ? '<p>Your saved returns are locked.</p><button class="btn primary" data-action="vault">Enter my passphrase</button>'
      : draftStarted() ? '' : '<p>You have no saved returns yet. Start one, and save it when you are ready.</p><button class="btn primary" data-guide="start-new">Start a return</button>'}
   <details class="quiet-details"><summary>Look at a finished example</summary>${exampleButtons()}</details>`);
};
function renameReturn() {
  modal('Rename this return', `<form>${input('new_name', 'Name', state.data.profile.name, 'text', '', 'required maxlength="80"')}<div class="form-actions"><button class="btn primary">Rename</button></div></form>`);
  setTimeout(() => dialog.querySelector('[name=new_name]')?.select(), 60);
  dialog.querySelector('form').addEventListener('submit', async e => { e.preventDefault(); await dialogTask(async () => {
    const data = structuredClone(state.data); data.profile.name = new FormData(e.target).get('new_name').trim();
    if (!data.profile.name) throw Error('Type a name.');
    await persistData(data); await refreshReturns(); render(); manageReturns();
  }); });
}

function deleteReturn() {
  const name = state.data.profile.name;
  modal('Delete this return?', `<p><strong>${esc(name)}</strong> and everything in it will be removed from this device. This cannot be undone, except from a backup.</p>${state.returns.length === 1 ? '<p>It is your only saved return, so your passphrase goes too. You choose a new one the next time you save.</p>' : ''}<form>${input('name', `Type ${esc(name)} to delete it`, '', 'text', '', 'required autocomplete="off"')}<div class="form-actions"><button type="button" class="btn" data-action="close">Keep it</button><button class="btn danger">Delete it</button></div></form>`);
  dialog.querySelector('form').addEventListener('submit', async e => { e.preventDefault(); await dialogTask(async () => {
    const typed = new FormData(e.target).get('name').trim();
    if (typed !== name) throw Error('That is not the same name.');
    const { last } = await json('/api/returns/' + state.data.profile.id, { method: 'DELETE', body: JSON.stringify({ name }) });
    if (last) { state.session.exists = state.session.unlocked = false; forgetReturn(); } else await refreshReturns();
    dialog.close(); screen = 'home';
    await loadReturn(state.returns[0]?.id || 'demo-simple'); notice(last ? 'Deleted, and your passphrase with it.' : 'Deleted.');
  }); });
}
const exampleButtons = () => `<div class="action-group"><button class="btn" data-guide="load" data-id="demo-salary">Salaried, ₹12 lakh</button><button class="btn" data-guide="load" data-id="demo-simple">Freelancer earning ₹14 lakh</button><button class="btn" data-guide="load" data-id="demo">Freelancer with investments</button></div>`;

// ---------------------------------------------------------------- the slip
const headNames = { business: 'Business and freelance', salary: 'Salary', gains: 'Capital gains', special: 'Crypto and winnings', other: 'Interest and dividends', house: 'House property' };

function slipRows(payload) {
  const r = payload.result, n = r.regimes[r.comparison_choice || 'new'], by = {};
  (r.plan?.statement || []).filter(x => x.section === 'income' && x.kind === 'item' && x.head).forEach(x => { by[x.head] = (by[x.head] || 0) + Number(x.amount); });
  const bal = Number(n.estimated_balance), extra = Number(n.interest) + Number(n.fees), paid = Number(n.payments) + Number(n.foreign_credit);
  const income = Object.entries(by).filter(([, v]) => v).map(([k, v]) => [k, (headNames[k] || k) + (k === 'salary' ? '<small>After the standard deduction</small>' : k === 'house' ? '<small>After 30% off and tax paid on it</small>' : ''), v]);
  // Until tax already paid is entered, only the tax itself is certain. A sum to pay would be wrong, and frightening.
  const known = payload.data.guide.completed.includes('payments') || paid > 0;
  if (!known) return { known, income, rows: [['total', 'Taxable income', Number(n.total_income), 'sub']], balance: Number(n.annual_tax), label: 'Tax for the year' };
  return { known, income, rows: [['total', 'Taxable income', Number(n.total_income), 'sub'], ['tax', 'Tax for the year', Number(n.annual_tax)],
    ...(paid ? [['paid', 'You already paid', -paid]] : []), ...(extra ? [['extra', (Number(n.fees) && Number(n.interest) ? 'Interest and late fee' : Number(n.fees) ? 'Late fee' : 'Interest') + (Number(n.fees) && r.plan?.deadline?.due_date ? `<small>Due date was ${fmtDate(r.plan.deadline.due_date)}</small>` : ''), extra]] : [])],
    balance: bal, label: bal < 0 ? 'Refund' : 'To pay', odd: tdsOdd(r) || payload.guide?.odd_tds, late: Number(n.fees) };
}
const signed = v => v < 0 ? '− ' + inr(-v) : inr(v);
let slipBefore = {};

function slipView(payload = state) {
  const s = slipRows(payload), now = Object.fromEntries([...s.income, ...s.rows].map(x => [x[0], x[2]]));
  now.balance = s.balance;
  const known = Object.keys(slipBefore).length, moved = k => !known || slipBefore[k] === now[k] ? '' : k in slipBefore ? 'changed' : 'changed fresh';
  const html = `<section class="slip" aria-label="Your tax"><h2>${state.guide.steps.every(k => payload.data.guide.completed.includes(k)) ? 'Your tax' : 'Your tax so far'}</h2>
   ${s.income.length ? '' : '<p class="empty-line">Your income appears here as you type it.</p>'}
   <dl>${[...s.income, ...s.rows].map(([k, label, v, cls]) => `<div class="${cls || ''} ${moved(k)}"><dt>${label}</dt><dd data-roll="slip-${k}" data-to="${v}">${signed(v)}</dd></div>`).join('')}
   <div class="total ${s.balance < 0 && !s.odd ? 'refund' : ''} ${moved('balance')}">${s.odd ? '<dt>Check the tax deducted</dt><dd>?</dd>' : `<dt>${s.label}</dt><dd data-roll="slip-balance" data-to="${Math.abs(s.balance)}" style="--len:${inr(Math.abs(s.balance)).length}">${inr(Math.abs(s.balance))}</dd>`}</div></dl>
   <p>${s.known ? `${payload.result.comparison_choice === 'old' ? 'Old' : 'New'} regime. It changes with each answer until you finish.` : 'Tax your employer or bank already took (TDS) comes off in a later step.'}</p></section>`;
  slipBefore = now;
  return html;
}
const runningTotal = (payload = state) => { const s = slipRows(payload); return s.odd ? '<small>Check the</small><strong>tax deducted</strong>' : `<small>${s.label}${s.known ? ' so far' : ''}</small><strong data-roll="running" data-to="${Math.abs(s.balance)}">${inr(Math.abs(s.balance))}</strong>${s.known && s.late ? `<small>${s.balance < 0 ? 'after' : 'with'} late fee</small>` : ''}`; };

// Recalculate while typing. Nothing is kept until Continue: this only redraws the slip.
// One sum at a time. What is typed meanwhile is worked out once, when that one is done, so a slow phone never falls behind.
function oneAtATime(work) {
  let busy = false, late = false;
  return async function next() {
    if (busy) { late = true; return; }
    busy = true;
    try { await work(); } finally { busy = false; if (late) { late = false; next(); } }
  };
}
// The figures shown belong to an earlier amount. Fade them and say why, so nobody takes them for the answer.
const noteOf = slip => [...(slip?.querySelectorAll('p') || [])].at(-1);
function figuresWait(slip, why) {
  const note = noteOf(slip);
  if (!note) return;
  note.dataset.usual ??= note.textContent;
  note.textContent = why;
  slip.classList.add('waiting');
}
function figuresReady(slip) {
  const note = noteOf(slip);
  if (note?.dataset.usual !== undefined) { note.textContent = note.dataset.usual; delete note.dataset.usual; }
  slip?.classList.remove('waiting');
}
const whyNot = e => e instanceof TypeError || /fetch/i.test(e.message) ? 'The sum could not be done just now. Change the amount to try again.' : e.message;
const SLOW = 900;      // after this long, say that it is being worked out

let liveTimer;
function bindLive() {
  const form = document.querySelector('#guide-form');
  if (!form) return;
  const wait = why => {
    figuresWait(document.querySelector('.slip-side .slip'), why);
    const bar = document.querySelector('.running');
    if (bar) bar.innerHTML = '<small>Not updated</small><strong>…</strong>';
  };
  const gone = () => saving || !form.isConnected;      // Continue was pressed: the page has moved on
  const work = oneAtATime(async () => {
    if (gone()) return;
    const wrong = [...form.querySelectorAll('.amount-input input:not([readonly])')].filter(x => !x.closest('[hidden]')).map(boxProblem).find(p => p?.[0] === 'error');
    if (wrong) { wait(`Not updated yet. ${wrong[1]}`); return; }
    const slow = setTimeout(() => { if (!gone()) wait('Working it out…'); }, SLOW);
    try {
      const asked = JSON.stringify(questionBody(form)), payload = await json('/api/guided/apply', { method: 'POST', body: asked });
      if (gone()) return;
      if (JSON.stringify(questionBody(form)) !== asked) {      // the box has moved on: this is the answer to an earlier amount
        wait('Working it out…');
        clearTimeout(liveTimer); liveTimer = setTimeout(work);
        return;
      }
      const side = document.querySelector('.slip-side'), bar = document.querySelector('.running');
      if (side) side.innerHTML = slipView(payload);
      if (bar) bar.innerHTML = runningTotal(payload);
      answered(document.activeElement);
    } catch (e) { if (!gone()) wait(`Not updated yet. ${whyNot(e)}`); } finally { clearTimeout(slow); }
  });
  form.addEventListener('input', () => { clearTimeout(liveTimer); liveTimer = setTimeout(work, 400); });
}

// ---------------------------------------------------------------- welcome
function welcomeView() {
  const d = state.result?.plan?.deadline, has = state.session.exists, y = yr();
  return `<section class="hero"><div class="hero-in"><div>
    <h1>Do your own income-tax return</h1>
    <p class="hero-lead">Answer plain questions and see what you owe or get back. Then copy each figure to the Income Tax portal, in the order it asks.</p>
    <div class="hero-actions">${has ? '<button class="btn primary" data-action="vault">Open my returns</button><button class="btn" data-guide="start">Start a new return</button>' : '<button class="btn primary" data-guide="start">Start a return</button><button class="btn" data-guide="start-doc">Read my Form 16 or AIS</button>'}</div>
    <p class="hero-aside">Already filed, or got a tax notice? <button class="text-button" data-guide="check">Check my return</button></p>
    <p class="hero-aside" data-place>Free, with no account. Your figures stay on this device.</p></div>
    <div class="hero-slip">${RINGS}<div class="punched"><form class="slip" id="quick"><label for="quick-salary">Try it: type your yearly salary</label>
     <div class="amount-input"><span aria-hidden="true">₹</span><input id="quick-salary" name="salary" type="text" inputmode="decimal" autocomplete="off" value="15,00,000" aria-describedby="quick-note"></div>
     <div id="quick-out" aria-live="polite"></div>
     <p id="quick-note">${esc(y.fy_label)}, new regime, salary only, before TDS.</p>
     <button class="btn" type="submit">Continue with this salary</button></form></div></div></div></section>
  <div class="welcome-body">
   ${d?.stage === 'belated' && d.days_left !== null ? `<p class="last-day"><span><strong>${d.days_left === 0 ? 'Today is' : `${d.days_left} day${d.days_left === 1 ? '' : 's'} left:`} ${d.days_left === 0 ? '' : fmtDate(d.belated_end) + ' is'} the last day to file a late return for ${esc(y.fy_label)}.</strong> After that, only an updated return with extra tax is possible.</span></p>` : ''}
   <h2>How it works</h2>
   <ol class="way"><li><div class="way-art">${scene('sources')}</div><h3>Your details</h3><p>One kind of income at a time. Every amount tells you where to find it, app by app.</p></li>
    <li><div class="way-art">${scene('deductions')}</div><h3>Your estimate</h3><p>What you pay or get back, the working line by line, and which regime costs less.</p></li>
    <li><div class="way-art">${scene('finish')}</div><h3>File it</h3><p>Each value in the portal’s own order, with a copy button, up to e-verification.</p></li></ol>
   <div class="facts"><section><h2>What it covers</h2><ul><li>Salary, pension, HRA and arrears</li><li>Freelance work and small business</li><li>Shares, funds, property and gold</li><li>US shares and foreign tax credit</li><li>Crypto, intraday and F&amp;O</li><li>Rent, home loans, interest and dividends</li></ul></section>
    <section><h2>Where your figures go</h2><p data-place>Nowhere. KhudTaxBharo runs on this device and has no account or tracking. You choose if and when to save, and what you save is locked with your passphrase.</p><p>It is a free helper, not a tax adviser, and not connected to the Income Tax Department. Compare its figures with the portal before you file.</p></section></div>
   <div class="examples"><p><strong>Want to look around first?</strong> Open a finished example with made-up figures.</p>${exampleButtons()}</div>
  </div>${footer()}`;
}

// The tax on a salary alone. tools/build_web.py uses it too, for the home page that is shown before the engine is there.
function quickOut(p) {
  const n = p.result.regimes.new, line = id => Number(n.trace.find(x => x.id === id)?.amount || 0), rebate = line('rebate');
  const rows = [['Taxable, after standard deduction', n.total_income], ['Tax at slab rates', line('normal_tax')], ...(rebate ? [['Rebate', -Math.abs(rebate)]] : []), ...(line('surcharge') ? [['Surcharge', line('surcharge')]] : []), ['Health and education cess', line('cess')]];
  return `<dl>${rows.map(([l, a]) => `<div><dt>${l}</dt><dd data-roll="try-${l}" data-to="${Number(a)}">${signed(Number(a))}</dd></div>`).join('')}<div class="total"><dt>Tax for the year</dt><dd data-roll="try-total" data-to="${Number(n.annual_tax)}" style="--len:${inr(n.annual_tax).length}">${inr(n.annual_tax)}</dd></div></dl>`;
}

function bindWelcome() {
  const form = document.querySelector('#quick');
  if (!form) return;
  const box = form.querySelector('input'), out = form.querySelector('#quick-out');
  let timer;
  const readable = v => isFinite(v) && v >= 0 && v <= AMOUNT_LIMIT;
  const work = oneAtATime(async () => {
    const v = uiAmount(box.value);
    if (!readable(v)) { figuresWait(form, v > AMOUNT_LIMIT ? 'That is more than this app can work with. Check for extra digits.' : 'Type an amount, for example 15,00,000 or 15 lakh.'); return; }
    const slow = setTimeout(() => figuresWait(form, 'Working it out…'), SLOW);
    try {
      const p = await json('/api/preview', { method: 'POST', body: JSON.stringify({ profile: { id: DRAFT, period: state.data.profile.period, residency: 'ROR', residency_confirmed: true, business_mode: 'none', foreign_assets: false, income_types: [] }, entries: [{ category: 'salary', amount: String(v), evidence: { confirmed: true } }] }) });
      if (uiAmount(box.value) !== v) { figuresWait(form, 'Working it out…'); clearTimeout(timer); timer = setTimeout(work); return; }      // as in bindLive
      out.innerHTML = quickOut(p);
      figuresReady(form);
      rollFigures(out);
    } catch (e) { figuresWait(form, whyNot(e)); } finally { clearTimeout(slow); }
  });
  box.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(work, 300); });
  box.addEventListener('blur', () => { const v = uiAmount(box.value); if (isFinite(v) && box.value.trim()) box.value = moneyInput(String(v)); });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    const v = uiAmount(box.value);
    if (!readable(v)) { box.focus(); return; }
    try {
      if (state.session.unlocked) { await newReturnDialog(); return; }
      await newDraft(state.data.profile.period, ['salary'], String(v));
      render(); window.scrollTo(0, 0);
    } catch (x) { notice(x.message); }
  });
  work();
}

// ---------------------------------------------------------------- home, once there is a return
function statusOf(r) {
  const actions = r.actions || r.blockers, cautions = r.cautions || [];
  return actions.length ? ['todo', `${actions.length} thing${actions.length === 1 ? '' : 's'} to finish`] : cautions.length ? ['draft', 'All answers in, still a draft'] : ['ready', 'Ready to file'];
}

function nextUp() {
  const r = state.result, d = r.plan?.deadline, steps = state.guide.steps, next = steps.find(k => !state.data.guide.completed.includes(k)), todo = (r.actions || r.blockers).find(x => todoKey(x));
  const by = d && d.days_left !== null ? ` ${d.days_left} day${d.days_left === 1 ? '' : 's'} left to ${d.stage === 'belated' ? 'file a late return' : d.stage === 'revised' ? 'correct the return' : 'file on time'}.` : '';
  const [title, text, button] = next ? [`Next: ${esc(names[next])}`, `Step ${steps.indexOf(next) + 1} of ${steps.length}.${by}`, `<button class="btn primary" data-guide="jump" data-key="${next}">${state.data.guide.started ? 'Continue' : 'Start'}</button>`]
    : todo ? ['One thing left to settle', esc(todo), `<button class="btn primary" data-guide="jump" data-key="${todoKey(todo)}" data-todo="${esc(todo)}">Go there</button>`]
      : d?.stage === 'filed' ? ['This return is filed', 'When the department’s notice arrives, check it here.', '<button class="btn primary" data-guide="check">Check my return</button>']
        : ['Your answers are in', `Now copy them to the portal.${by}`, '<button class="btn primary" data-guide="file">File it</button>'];
  const picture = next || (todo ? todoKey(todo) : 'finish');
  return `<section class="step-hero next-up"><div class="step-hero-text"><h2>${title}</h2><p>${text}</p>${button}</div><div class="step-hero-art">${scene(picture)}</div></section>`;
}

function docsView() {
  const sel = new Set(state.guide.selected), g = state.data.guide, src = state.data.entries.map(e => e.evidence?.source || '').join(' | ');
  const stepDone = k => g.completed.includes(k);
  const items = [['AIS', 'Annual Information Statement: every income and TDS reported against your PAN', /Annual Information Statement|\bAIS\b/.test(src), 'ais']];
  if (sel.has('salary')) items.push(['Form 16', 'Salary and TDS, from each employer', /Form 16/.test(src), 'form16']);
  if (sel.has('india') || sel.has('crypto') || sel.has('trading') || sel.has('foreign')) items.push(['Broker & exchange reports', 'Gains, dividends, crypto and US stocks (Groww, INDmoney, CoinSwitch…)', / report/i.test(src), 'broker']);
  if (sel.has('foreign')) items.push(['Form 1042-S / Form 67 sheet', 'US tax on your dividends, for Form 67', ['yes', 'no'].includes(g.answers.form67), null]);
  if (sel.has('interest')) items.push(['Bank interest certificates', 'Savings and deposit interest', stepDone('interest'), null]);
  if (sel.has('freelance')) items.push(['Invoices & bank statements', 'What clients paid you in the year', stepDone('freelance'), null]);
  if (sel.has('business')) items.push(['Sales records / GST returns', 'Turnover, split into digital and cash', stepDone('business'), null]);
  if (sel.has('sales')) items.push(['Sale & purchase deeds', 'For each property or asset you sold', stepDone('sales'), null]);
  if (sel.has('property')) items.push(['Rent agreement / loan certificate', 'Rent received and home-loan interest', stepDone('property'), null]);
  items.push(['Form 26AS', 'The department’s list of tax deducted: compare it with your amounts before you file', stepDone('finish'), null]);
  const done = items.filter(x => x[2]).length;
  return `<section class="block" aria-labelledby="docs-title"><div class="panel-head"><h2 id="docs-title">Documents for this return</h2><span class="muted">${done} of ${items.length} done</span></div>
   <ul class="doc-list">${items.map(([name, why, ok, read]) => `<li class="${ok ? 'ok' : ''}"><span class="doc-state" aria-hidden="true">${ok ? ic('check') : ''}</span><span class="doc-text"><strong>${name}</strong><small>${why}</small></span>${ok ? `<span class="doc-tag">${read ? 'Read' : name === 'Form 26AS' ? 'You said you checked it' : 'Amount typed'}</span>` : read ? `<button class="btn compact" data-guide="doc" data-kind="${read}">Read it</button>` : '<span class="doc-tag todo">To do</span>'}</li>`).join('')}</ul></section>`;
}

function datesView() {
  const pl = state.result?.plan, d = pl?.deadline;
  if (!d) return '';
  const today = state.session.today || new Date().toISOString().slice(0, 10);
  const ev = [[`${yr().fy1}-03-31`, 'Income year ends', 'All of the year’s income is in']];
  if (pl.advance?.needed) pl.advance.instalments.forEach(i => ev.push([i.due, `Advance tax: ${Math.round(Number(i.share) * 100)}% of the year’s tax`, i.status === 'done' ? 'Paid' : i.status === 'missed' ? 'Missed: interest applies' : `${inr(i.pay)} to pay`]));
  ev.push([d.due_date, 'Return due date', 'File by this date to keep every option']);
  ev.push([d.belated_end, 'Last date for a belated return', 'A late fee applies; after this only ITR-U']);
  if (d.stage === 'filed') ev.push([d.revised_end, 'Last date to revise', 'Fix a mistake in the filed return']);
  ev.sort((a, b) => a[0].localeCompare(b[0]));
  const days = iso => Math.round((new Date(iso + 'T00:00:00') - new Date(today + 'T00:00:00')) / 864e5);
  let html = '', marked = false;
  for (const [iso, label, note] of ev) {
    if (!marked && iso >= today) { html += `<li class="today"><span class="t-dot"></span><span class="t-date">Today</span><span class="t-text"><strong>${fmtDate(today)}</strong></span></li>`; marked = true; }
    const n = days(iso);
    html += `<li class="${n < 0 ? 'past' : n <= 30 ? 'soon' : ''}"><span class="t-dot"></span><span class="t-date">${fmtDate(iso)}</span><span class="t-text"><strong>${label}</strong><small>${n < 0 ? '' : n === 0 ? 'Today. ' : `In ${n} day${n === 1 ? '' : 's'}. `}${note}</small></span></li>`;
  }
  if (!marked) html += `<li class="today"><span class="t-dot"></span><span class="t-date">Today</span><span class="t-text"><strong>${fmtDate(today)}</strong></span></li>`;
  return `<section class="block" aria-labelledby="dates-title"><div class="panel-head"><h2 id="dates-title">Key dates</h2></div><ol class="timeline">${html}</ol></section>`;
}

function homeView() {
  const p = state.data.profile;
  return `<h1>${p.name && p.name !== 'My return' ? `${esc(p.name)}: ` : 'Your '}${esc(yr().fy_label)} return</h1>
  <p class="question-subtitle">${state.data.guide.completed.includes('sources') ? `${(state.result.form || '').replace(' candidate', '')} is the form for you, going by your answers so far.` : 'Your first answers decide which ITR form you need.'}</p>
  ${nextUp()}${advanceView(true)}
  <div class="home-cols"><div>${docsView()}${datesView()}</div><aside class="slip-side">${slipView()}<p><button class="text-button" data-guide="result">See the full estimate</button></p></aside></div>`;
}

function questionsView() {
  const steps = state.guide.steps, i = steps.indexOf(question), done = state.data.guide.completed;
  const begun = done.includes('sources') || isSample(state.data.profile.id), count = begun ? `Step ${i + 1} of ${steps.length}` : 'Step 1. Your income decides how many steps follow';
  return `<p class="step-line">${count}</p>
   <details class="step-menu"><summary><span>${!isDraft() && !isSample(state.data.profile.id) ? `<small class="menu-who">${esc(state.data.profile.name)}</small>` : ''}<strong>${esc(names[question])}</strong> <small class="muted">${begun ? `${i + 1} of ${steps.length}` : 'first step'}</small></span></summary><div>${steps.map(k => `<button type="button" data-guide="jump" data-key="${k}" class="${k === question ? 'current' : ''} ${done.includes(k) ? 'done' : ''}" ${k === question ? 'aria-current="step"' : ''}><span class="mark">${done.includes(k) ? ic('check') : ''}</span><span>${esc(names[k])}${done.includes(k) ? '<span class="sr-only"> (done)</span>' : ''}</span></button>`).join('')}</div></details>
   <div class="dots" role="progressbar" aria-label="Steps answered" aria-valuemin="0" aria-valuemax="${steps.length}" aria-valuenow="${steps.filter(k => done.includes(k)).length}">${steps.map(k => `<i class="${k === question ? 'now' : done.includes(k) ? 'done' : ''}"></i>`).join('')}</div>
   <form id="guide-form" class="question-card"><input type="hidden" name="step" value="${question}">
   ${focusTodo && todoKey(focusTodo) === question && !(question === 'finish' && state.data.guide.recheck) ? `<div class="todo-banner" role="status"><strong>${esc(focusTodo)}</strong><span>It is outlined below.</span></div>` : ''}
   ${stepBody()}<p class="save-note">Amounts are for the full year, in rupees. You can type 15 lakh, or a sum like 5,000 + 2,000.</p>
   <div class="question-actions"><div class="question-error" role="alert" id="question-error"></div><div class="running">${runningTotal()}</div>${i && !answeredBefore() && !focusTodo ? '<button type="button" class="btn" data-guide="back">Back</button>' : ''}<button class="btn primary" type="submit">${focusTodo ? 'Done' : question === 'finish' ? 'See estimate' : answeredBefore() ? 'Update estimate' : 'Continue'}</button></div></form>`;
}

// The step's title, what to have ready and its picture, in one tinted header. Phones leave the picture out.
function decorateStep() {
  const form = document.querySelector('#guide-form'), h1 = form?.querySelector('h1'), sub = form?.querySelector('.question-subtitle');
  if (!h1 || !sub) return;
  const hero = document.createElement('div'), needs = ['finish', 'sources'].includes(question) ? [] : NEEDS[question] || [];
  hero.className = 'step-hero';
  hero.innerHTML = `<div class="step-hero-text"></div><div class="step-hero-art">${scene(question)}</div>`;
  h1.before(hero);
  hero.firstElementChild.append(h1, sub);
  if (needs.length) hero.insertAdjacentHTML('beforeend', `<div class="needs"><strong>Have ready</strong>${needs.map(([label, icon]) => `<span class="need-chip">${ic(icon)}${esc(label)}</span>`).join('')}</div>`);
  // A draft can still change year on the first step, before any amount is in it.
  const years = state.session.years || [];
  if (question === 'sources' && isDraft() && years.length > 1) {
    const entered = state.data.entries.length > 0, now = state.data.profile.period;
    hero.insertAdjacentHTML('afterend', `<details class="quiet-details" id="draft-year"><summary>For income earned ${esc(yr().range)}${entered ? '' : '. Change the year'}</summary>${entered ? '<p>To do another year, start a new return from My returns.</p>' : `<div class="choices">${years.slice().reverse().map(y => `<label class="choice"><input type="radio" name="draft-period" value="${esc(y.id)}" ${y.id === now ? 'checked' : ''}><span><strong>${esc(y.range)}</strong><br><small class="muted">${esc(y.year_line)}</small></span></label>`).join('')}</div>`}</details>`);
    form.querySelectorAll('[name=draft-period]').forEach(r => r.addEventListener('change', async () => {
      try { await newDraft(r.value, [...form.querySelectorAll('[name=source]:checked')].map(x => x.value)); render(); } catch (e) { notice(e.message); }
    }));
  }
}

// ---------------------------------------------------------------- frame
function rail() {
  const steps = state.guide.steps, done = state.data.guide.completed, todo = leftToDo();
  const here = on => on ? 'current' : '', now = on => on ? 'aria-current="page"' : '';
  const step = k => { const on = screen === 'questions' && question === k, ok = done.includes(k); return `<li><button class="${here(on)} ${ok ? 'done' : ''}" data-guide="jump" data-key="${k}" ${on ? 'aria-current="step"' : ''}>${ic(k)}<span>${esc(names[k])}${ok ? '<span class="sr-only"> (done)</span>' : ''}</span>${ok ? ic('check', 'tick') : ''}</button></li>`; };
  return `<aside class="rail" aria-label="Your return"><nav>
    <button class="${here(screen === 'home')}" data-guide="home" ${now(screen === 'home')}>${ic('home')}<span>Home</span></button>
    <p class="part"><b class="num">1</b>Your details</p><ol class="steps">${steps.map(step).join('')}</ol>
    <button class="part ${here(screen === 'result')}" data-guide="result" ${now(screen === 'result')}><b class="num">2</b><span>Your estimate</span>${todo ? `<b class="count">${todo} to do</b>` : ''}</button>
    <button class="part ${here(screen === 'file')}" data-guide="file" ${now(screen === 'file')}><b class="num">3</b><span>File it</span></button></nav>
   <div class="rail-tools"><button data-guide="doc" data-kind="any">${ic('doc')}<span>Read documents</span></button>
    <button class="${here(screen === 'check')}" data-guide="check" ${now(screen === 'check')}>${ic('check')}<span>Check my return</span></button>
</div></aside>`;
}

// ---------------------------------------------------------------- the Filed stamp
// The reward for doing it yourself. It carries no name, amount or date, and it is not the department's acknowledgement.
function stampCard() {
  if (isSample(state.data.profile.id) || !doneSteps().includes('verify')) return '';
  const share = navigator.canShare && navigator.share ? '<button class="btn" data-stamp="share">Share it</button>' : '';
  return `<section class="stamp-card" aria-labelledby="stamp-title"><img src="/static/filed-stamp.png" width="600" height="712" alt="A KhudTaxBharo stamp, postmarked: Filed by me"><div><h2 id="stamp-title">You filed it yourself.</h2><p>This stamp is yours to keep or share. It has nothing from your return on it. It is just for fun: your proof of filing is the acknowledgement (ITR-V) from the portal.</p><div class="action-group"><a class="btn primary" href="/static/filed-stamp.png" download="filed-by-me.png">Save the stamp</a>${share}</div></div></section>`;
}
document.addEventListener('click', async e => {
  if (!e.target.closest('[data-stamp]')) return;
  try {
    const file = new File([await (await fetch('/static/filed-stamp.png')).blob()], 'filed-by-me.png', { type: 'image/png' });
    await navigator.share(navigator.canShare({ files: [file] }) ? { files: [file], text: 'I filed my own income-tax return.' } : { text: 'I filed my own income-tax return.' });
  } catch { /* closed without sharing */ }
});

// ---------------------------------------------------------------- did you file with it?
// A short form on another site. It opens only when someone presses the link, and the app tells it nothing: no name, no figures, not even that it
// was opened from here. While this is empty, nothing about it is shown. Put only the form's public link here, never the one for editing it.
const FILED_FORM = 'https://docs.google.com/forms/d/e/1FAIpQLSfcxL5WIMrC8MIUxP0qpzZEFjOjO6aNWLFNEoLnrYezyHbJ_A/viewform';
let filedNow = '';      // the answer given since the page was opened; a private window cannot remember it
const filedAnswer = () => { try { return filedNow || localStorage.getItem('taxorax-filed'); } catch { return filedNow; } };
const answerFiled = value => { filedNow = value; try { localStorage.setItem('taxorax-filed', value); } catch { /* private window */ } };
const filedLink = (text, cls) => `<a class="${cls}" href="${FILED_FORM}" target="_blank" rel="noopener noreferrer" data-filed>${text}</a>`;
function filedCard() {
  if (!FILED_FORM || filedAnswer() || isSample(state.data.profile.id) || !doneSteps().includes('verify')) return '';
  return `<section class="support" aria-labelledby="filed-title"><div><h2 id="filed-title">You’ve filed your return. Well done!</h2><p>Did KhudTaxBharo help? Tell us, so others know it works. This opens a short Google form in a new tab. Nothing from your return goes with it.</p></div><div class="action-group">${filedLink('Tell us', 'btn primary')}<button class="btn" data-guide="filed-no">No thanks</button></div></section>`;
}
// One question at a time. After a "No thanks", the next one waits for another visit.
const afterFiling = () => filedCard() || (filedNow === 'no' ? '' : supportCard());
document.addEventListener('click', e => {
  if (!e.target.closest('[data-filed]')) return;
  answerFiled('told');
  setTimeout(() => {      // the link opens first
    const y = window.scrollY;
    if (screen === 'file') { render(); window.scrollTo({ top: y, behavior: 'instant' }); }
    notice('Thank you. The form is open in a new tab.');
  }, 300);
});

// ---------------------------------------------------------------- donations
// Shown once a person has filed, never before, and never again after "No thanks" or "I've paid". With no UPI ID set, nothing shows.
function supportCard() {
  let refused = null;
  try { refused = localStorage.getItem('taxorax-support'); } catch { /* private window */ }
  if (!SUPPORT.upi || refused || isSample(state.data.profile.id) || !doneSteps().includes('verify')) return '';
  return `<section class="support" aria-labelledby="support-title"><div><h2 id="support-title">Did KhudTaxBharo make filing easier?</h2><p>It’s free, with no ads. If it helped you, you can support the work with any amount.</p></div><div class="action-group"><button class="btn primary" data-guide="support">Support KhudTaxBharo</button><button class="btn" data-guide="support-no">No thanks</button></div></section>`;
}

function supportDialog() {
  modal('Support KhudTaxBharo', `<p>Any amount helps, and KhudTaxBharo stays free either way.</p>
   <div class="support-pay"><figure><svg viewBox="-4 -4 ${SUPPORT.size + 8} ${SUPPORT.size + 8}" role="img" aria-label="UPI QR code for ${esc(SUPPORT.upi)}" shape-rendering="crispEdges"><path d="${SUPPORT.qr}"/></svg><figcaption>Scan with any UPI app</figcaption></figure>
    <div><p class="support-id"><span>UPI ID</span><strong>${esc(SUPPORT.upi)}</strong></p>
     <div class="action-group"><a class="btn primary support-open" href="${esc(SUPPORT.link)}">Open my UPI app</a><button class="btn" data-guide="support-copy">Copy UPI ID</button></div>
     <p class="field-note">Your UPI app shows the developer’s name before you pay.<span class="support-open"> If it won’t open from here, copy the ID and pay from the app.</span></p></div></div>
   <div class="support-ask"><span>All done?</span><button class="btn" data-guide="support-paid">I’ve paid</button></div>
   <p class="field-note">KhudTaxBharo is never told who pays or how much, and nothing from your return is shared. A donation does not get an 80G deduction.</p>`);
}

// A UPI payment tells nothing to a web page, so the person says it and the app takes their word.
function supportThanks() {
  try { localStorage.setItem('taxorax-support', 'paid'); } catch { /* private window */ }
  document.querySelector('.support')?.remove();
  modal('Thank you', `<div class="support-thanks">${scene('deductions')}<p><strong>Your support means a lot.</strong></p><p>It helps keep KhudTaxBharo free for everyone, and up to date with each year’s tax rules.</p><p class="field-note">Your UPI app has the receipt. KhudTaxBharo can’t see the payment.</p><button class="btn primary" data-action="close">Close</button></div>`);
}

// Back from the UPI app on a phone: point to the button, without claiming the payment went through.
let supportOpened = false;
document.addEventListener('click', e => { if (e.target.closest('a.support-open')) supportOpened = true; });
document.addEventListener('visibilitychange', () => {
  const ask = dialog.open && dialog.querySelector('.support-ask');
  if (document.hidden || !supportOpened || !ask) return;
  supportOpened = false;
  ask.classList.add('back');
  ask.querySelector('span').textContent = 'Did the payment go through?';
  ask.querySelector('button').focus();
});

// While questions are still open, a count of to-dos only repeats that. It shows once the answers are in.
const leftToDo = () => state.guide.steps.every(k => k === 'finish' || state.data.guide.completed.includes(k)) ? (state.result?.actions || []).length : 0;

const footer = () => `<footer class="site-foot"><span><button class="text-button" data-guide="rules">${ic('rules')}Tax rules and updates</button>${FILED_FORM ? ` ${filedLink(ic('told') + 'Tell us you filed', 'text-button')}` : ''}${SUPPORT.upi ? ' <button class="text-button" data-guide="support">' + ic('heart') + 'Support KhudTaxBharo</button>' : ''}</span><span class="made-by"><span>Developed by</span> <a href="https://github.com/Servzik" target="_blank" rel="noopener noreferrer">${ic('person')}Servzik</a> <a href="https://github.com/Servzik/KhudTaxBharo" target="_blank" rel="noopener noreferrer">${ic('code')}Source code</a> <a href="https://github.com/Servzik/KhudTaxBharo/blob/main/LICENSE" target="_blank" rel="noopener noreferrer">${ic('licence')}AGPL-3.0</a></span></footer>`;

function topBar(sample) {
  const own = !sample && !isDraft();
  const status = own ? `<span class="save-state">${ic('lock')}<span data-place>Saved on this device</span></span>`
    : draftStarted() ? '<span class="save-state unsaved"><span>Not saved</span></span><button class="btn compact primary" data-action="vault">Save</button>' : '';
  return `<header class="top"><div class="top-in"><a class="brand" href="#" data-guide="home"><img src="/static/favicon.svg" alt=""><img class="brand-name" src="/static/logo.svg" alt="KhudTaxBharo"></a><span class="top-year">${esc(yr().short || '')}</span>${own ? `<span class="top-who"><span class="sr-only">Return of </span>${esc(state.data.profile.name)}</span>` : ''}
   <div class="top-end">${status}<button class="btn compact" data-guide="manage">My returns</button>${state.session.unlocked ? '<button class="text-button" data-guide="lock">Lock</button>' : ''}</div></div></header>`;
}

const VIEWS = { home: () => homeView(), questions: () => questionsView(), result: () => resultView(), file: () => filingView(), check: () => checkView() };
let shownStep = '';

render = function () {
  if (!state.data || !state.guide) return;
  const sample = isSample(state.data.profile.id), welcome = sample && screen === 'home';
  const visit = sample && screen === 'check';      // checking a notice needs no return, so leave the example out of it
  if (screen === 'questions' && !state.guide.steps.includes(question)) question = state.guide.steps[0];
  const at = state.data.profile.id + screen;
  if (at !== shownStep) { slipBefore = {}; shownStep = at; }      // highlight changes only while staying on the questions
  const tabs = [['home', 'Home'], ['questions', 'Details'], ['result', 'Estimate'], ['file', 'File it']], todo = leftToDo();
  const strip = visit ? '<p><button class="text-button" data-guide="home">Back to the start</button></p>' : sample ? '<div class="sample-strip"><span><strong>This is an example with made-up figures.</strong> Nothing you change here is kept.</span>' + (state.returns.length ? '<button type="button" class="btn compact" data-guide="manage">Back to my returns</button>' : '<button type="button" class="btn compact" data-guide="start">Start a return</button>') + '</div>' : '';
  document.body.dataset.screen = screen;
  app.innerHTML = topBar(sample) + (welcome ? `<main id="main" tabindex="-1">${welcomeView()}</main>` : `<div class="frame ${screen === 'questions' ? 'with-slip' : visit ? 'single' : ''}">${visit ? '' : rail()}
   <main id="main" class="work" tabindex="-1">
    ${visit ? '' : `<nav class="tabs" aria-label="Your return">${tabs.map(([k, l]) => `<button data-guide="${k}" class="${screen === k ? 'active' : ''}" ${screen === k ? 'aria-current="page"' : ''}>${l}${k === 'result' && todo && screen !== 'result' ? ` <b class="count" aria-label="${todo} to do">${todo}</b>` : ''}</button>`).join('')}</nav>`}
    <div id="notices">${strip}${state.undo?.id === state.data.profile.id ? `<div class="undo-strip" role="status"><span><strong>${esc(state.undo.text)}</strong> Check them in each question.</span><button type="button" class="btn compact" data-guide="undo">Take them out again</button><button type="button" class="btn compact" data-guide="undo-keep">Keep them</button></div>` : ''}</div>${screen === 'questions' && question !== 'sources' ? '' : yearNote()}
    ${VIEWS[screen]()}${footer()}
   </main>${screen === 'questions' ? `<aside class="slip-side" aria-live="polite">${slipView()}</aside>` : ''}</div>`);
  document.title = `${document.querySelector('#main h1')?.textContent || 'Income-tax return'} | KhudTaxBharo`;
  if (screen === 'questions') { decorateStep(); bindLive(); }
  if (welcome) bindWelcome();
  showUpdateBanner();
  bindGuide();
  enliven();
};
