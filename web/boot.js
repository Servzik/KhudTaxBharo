'use strict';
// Online edition. There is no server: requests to /api/ are answered by the Python engine in a
// background worker of this same page (engine.js), so nothing a person types leaves the browser.
window.KHUDTAXBHARO_ONLINE = { storage: true, onSaved: null };
(() => {
  const version = document.currentScript.dataset.version;
  const waiting = new Map();
  let next = 1, worker, opened;
  const ready = new Promise(resolve => { opened = resolve; });
  const el = id => document.getElementById(id);

  function progress(text, done) {
    if (el('boot-text')) el('boot-text').textContent = text;
    document.querySelectorAll('.boot-bar i, .boot-line i').forEach(bar => { bar.style.width = Math.round(done * 100) + '%'; });
  }
  // ---- the home page is already on screen: tools/build_web.py drew it into the page. Until the engine answers, what a person
  // types and presses is kept, and done for them as soon as it can be.
  const home = document.querySelector('#app[data-until]');
  let wanted = null, typed = null, shown = !home;
  const card = el('boot-wait');
  // The figures on screen are for another salary or year: dots cover them, and the box keeps its size.
  const cover = () => { for (const d of document.querySelectorAll('#quick-out dd')) { d.classList.add('not-yet'); d.setAttribute('aria-hidden', 'true'); } };
  const pick = b => 'button' + ['guide', 'action', 'id', 'key'].filter(k => b.dataset[k] !== undefined).map(k => `[data-${k}=${JSON.stringify(b.dataset[k])}]`).join('');
  function early(event) {
    if (shown || !event.target.closest?.('#app')) return;
    if (event.type === 'input') {
      if (event.target.id !== 'quick-salary') return;
      typed = event.target.value;
      cover();
      return;
    }
    const button = event.target.closest('button, a[data-guide]');
    if (event.type === 'click' && (!button || button.type === 'submit' && button.form)) return;      // links and folded texts work already; a form sends "submit"
    event.preventDefault(); event.stopImmediatePropagation();
    if (button?.dataset.guide === 'home') return;
    wanted = event.type === 'submit' ? '#quick' : pick(button);
    card.hidden = false;
  }
  if (home) {
    for (const type of ['click', 'submit', 'input']) window.addEventListener(type, early, true);
    try {      // someone with saved returns sees "Open my returns" at once
      if ('changed' in (JSON.parse(localStorage.getItem('taxorax-backup')) || {})) document.querySelector('.hero-actions').replaceChildren(el('home-returning').content);
    } catch { /* private window */ }
    if (new Date().toISOString().slice(0, 10) > home.dataset.until) {      // the page was drawn for a year that is now over
      for (const old of document.querySelectorAll('.top-year, #quick-note')) old.textContent = '';
      cover();
    }
  }
  const online = window.KHUDTAXBHARO_ONLINE;
  online.before = () => shown ? null : ({ y: window.scrollY, figures: el('quick-out')?.innerHTML, id: document.activeElement?.id, from: document.activeElement?.selectionStart, to: document.activeElement?.selectionEnd });
  online.after = was => {
    if (shown) return;
    shown = true;
    started();
    for (const type of ['click', 'submit', 'input']) window.removeEventListener(type, early, true);
    card.remove(); document.querySelector('.boot-line')?.remove();
    const box = el('quick-salary');
    if (box) el('quick-out').innerHTML = was.figures;      // until the new ones are there: an empty box for a moment makes the page jump
    if (box && typed !== null) { box.value = typed; box.dispatchEvent(new Event('input', { bubbles: true })); }
    if (was.id && el(was.id)) { el(was.id).focus({ preventScroll: true }); try { el(was.id).setSelectionRange(was.from, was.to); } catch { /* not a text box */ } }
    window.scrollTo({ top: was.y, behavior: 'instant' });
    if (wanted) setTimeout(() => { const t = document.querySelector(wanted); if (t?.requestSubmit) t.requestSubmit(); else t?.click(); });
  };

  function stop(title, text) {
    shown = true; card?.remove(); document.querySelector('.boot-line')?.remove();
    const main = document.createElement('main'), h = document.createElement('h1'), p = document.createElement('p'), b = document.createElement('button'), q = document.createElement('p'), a = document.createElement('a');
    main.className = 'boot'; h.textContent = title; p.textContent = text;
    b.className = 'btn primary'; b.textContent = 'Try again'; b.onclick = () => location.reload();
    a.href = 'https://github.com/Servzik/KhudTaxBharo/releases/latest'; a.textContent = 'get the desktop version'; a.rel = 'noopener noreferrer';
    q.append('Or ', a, '.');
    main.append(h, p, b, q);
    el('app').replaceChildren(main);
  }

  // One script lost on a weak connection would leave a page that looks right and does nothing. Load it again once by itself; after that, say so.
  let broken = false;
  function lost() {
    if (broken) return;
    broken = true;
    let again = false;
    try { again = !sessionStorage.getItem('taxorax-again'); if (again) sessionStorage.setItem('taxorax-again', 'yes'); } catch { /* private window: ask the person instead */ }
    if (again) location.reload(); else stop('Part of KhudTaxBharo did not arrive', 'Check your internet connection and try again.');
  }
  window.addEventListener('error', event => { if (event.target?.tagName === 'SCRIPT') lost(); }, true);      // this script runs first, so it sees the others fail
  window.addEventListener('load', () => { if ([...document.querySelectorAll('link[rel=stylesheet]')].some(x => !x.sheet)) lost(); });
  const started = () => { try { sessionStorage.removeItem('taxorax-again'); } catch { /* private window */ } };
  // The engine is there, so the page must follow. If it has not after this long, something else went wrong.
  const watch = () => setTimeout(() => { if (!shown) lost(); }, 30000);

  // A part that is still on its way, such as the document reader, was asked for.
  function fetching(on) {
    let note = el('fetching');
    if (on && !note) { note = document.createElement('div'); note.id = 'fetching'; note.className = 'boot-wait'; note.setAttribute('role', 'status'); note.textContent = 'Getting this part ready. It is needed only once…'; (document.querySelector('dialog[open]') || document.body).append(note); }
    if (!on) note?.remove();
  }

  // Two tabs would each hold their own copy of the vault and overwrite one another, so only one may open.
  const alone = () => !navigator.locks ? Promise.resolve(true) : new Promise(resolve => {
    navigator.locks.request('taxorax-vault', { ifAvailable: true }, lock => { resolve(!!lock); return lock ? new Promise(() => {}) : undefined; });
  });

  async function begin() {
    if (!window.Worker || !window.WebAssembly || !window.indexedDB) return stop('This browser is too old for KhudTaxBharo', 'Update it, or open this page in a recent Chrome, Edge, Firefox or Safari.');
    if (!(await alone())) return stop('KhudTaxBharo is already open in another tab', 'Use that tab, or close it and try again. One tab at a time keeps your saved return safe.');
    const engine = new URL(`static/engine.js?v=${version}`, document.baseURI).href;
    // A worker made from a blob inherits this page's security policy, which allows connections to this site only.
    const blob = URL.createObjectURL(new Blob([`import ${JSON.stringify(engine)};`], { type: 'text/javascript' }));
    worker = new Worker(blob, { type: 'module' });
    worker.onerror = () => stop('KhudTaxBharo could not start', 'Check your internet connection and try again.');
    worker.onmessage = ({ data }) => {
      if (data.type === 'progress') progress(data.text, data.done);
      else if (data.type === 'ready') { window.KHUDTAXBHARO_ONLINE.storage = data.storage; opened(); watch(); }
      else if (data.type === 'failed') stop('KhudTaxBharo could not start', 'Check your internet connection and try again. (' + data.detail.slice(0, 200) + ')');
      else if (data.type === 'fetching') fetching(data.on);
      else if (data.type === 'saved') window.KHUDTAXBHARO_ONLINE.onSaved?.(data.exists);
      else if (data.type === 'response') {
        const { resolve, reject } = waiting.get(data.id);
        waiting.delete(data.id);
        if (data.error) reject(Error('Something went wrong in the tax engine. Reload the page and try again.'));
        else resolve(new Response(data.body, { status: data.status, headers: data.headers }));
      }
    };
  }

  const network = window.fetch.bind(window);
  window.fetch = async (input, options = {}) => {
    const address = typeof input === 'string' ? input : input.url;
    if (!address.startsWith('/api/')) return network(input, options);
    const body = options.body === undefined || options.body === null ? new ArrayBuffer(0) : await new Response(options.body).arrayBuffer();
    await ready;
    const [path, query = ''] = address.split('?');
    const id = next++;
    return new Promise((resolve, reject) => {
      waiting.set(id, { resolve, reject });
      worker.postMessage({ id, method: options.method || 'GET', path: decodeURIComponent(path), query, headers: Object.entries(options.headers || {}).map(([k, v]) => [k, String(v)]), body }, [body]);
    });
  };
  begin();
})();
