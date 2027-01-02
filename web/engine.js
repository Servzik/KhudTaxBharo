// Background worker of the online edition: Python, the tax engine and the vault file.
// It answers requests from the page and keeps the encrypted vault in this browser's IndexedDB.
const version = new URL(import.meta.url).searchParams.get('v') || '';
const base = new URL('../', import.meta.url);
const say = (text, done) => postMessage({ type: 'progress', text, done });

// ---- storage: one record, the encrypted vault exactly as the desktop app writes it
function openStore() {
  return new Promise((resolve, reject) => {
    const r = indexedDB.open('taxorax', 1);
    r.onupgradeneeded = () => r.result.createObjectStore('files');
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error);
    r.onblocked = () => reject(Error('Storage is in use by another tab.'));
  });
}
async function store(mode, work) {
  const db = await openStore();
  try {
    return await new Promise((resolve, reject) => {
      const tx = db.transaction('files', mode, { durability: 'strict' });
      const request = work(tx.objectStore('files'));
      tx.oncomplete = () => resolve(request.result);
      tx.onabort = tx.onerror = () => reject(tx.error || Error('The browser refused to save.'));
    });
  } finally { db.close(); }
}

// What is downloaded when. The page needs only "start". The rest follows in this order while it is already in use.
const PACKAGES = {
  start: ['fastapi', 'pydantic', 'pyyaml'],
  save: ['cryptography'],
  read: ['pdfplumber', 'pdfminer-six', 'pillow', 'charset-normalizer', 'openpyxl', 'et-xmlfile', 'xlrd', 'msoffcrypto-tool', 'olefile'],
  write: ['reportlab'],
};
const LATER = ['save', 'read', 'write'];
// What a request needs beyond the start. One that is not listed waits for everything, so a new request can never run too early.
// Returns, backups and the like need no entry of their own: they work only after /api/unlock, which waits for "save".
const NEEDS = [
  [/^\/api\/(session|preview|residency|check-return|draft-file|lock|backup|restore|wipe|returns|returns\/[^/]+|guided\/.+|rules\/.+|rules-update\/.+|examples\/.+)$/, []],
  [/^\/api\/unlock$/, ['save']],
];

let py, bridge, queue = Promise.resolve();
const loading = {}, here = new Set();

function load(group) {
  return loading[group] ??= py.loadPackage(PACKAGES[group], { messageCallback() {}, errorCallback() {} }).then(() => {
    const got = Object.keys(py.loadedPackages).map(name => name.toLowerCase().replaceAll('_', '-'));      // "Pillow", "pydantic_core"
    if (!PACKAGES[group].every(name => got.includes(name))) throw Error('Some of it was not downloaded.');
    here.add(group);
  }).catch(error => { loading[group] = undefined; throw error; });      // so that the next request tries again
}
// Resolves to false when a part cannot be downloaded.
async function partsFor(path) {
  const missing = (NEEDS.find(([pattern]) => pattern.test(path))?.[1] || LATER).filter(group => !here.has(group));
  if (!missing.length) return true;
  const slow = setTimeout(() => postMessage({ type: 'fetching', on: true }), 300);
  try { for (const group of missing) await load(group); return true; } catch { return false; } finally { clearTimeout(slow); postMessage({ type: 'fetching', on: false }); }
}

async function begin() {
  let vault = null, storage = true;
  try { vault = (await store('readonly', s => s.get('vault'))) || null; } catch { storage = false; }

  say('Downloading the tax engine…', 0.1);
  const { loadPyodide } = await import(new URL('pyodide/pyodide.mjs', base).href);
  const appZip = fetch(new URL(`app.zip?v=${version}`, base)).then(r => { if (!r.ok) throw Error('The app could not be downloaded.'); return r.arrayBuffer(); });
  py = await loadPyodide({ indexURL: new URL('pyodide/', base).href });
  say('Loading the tax engine…', 0.6);
  await load('start');
  say('Loading the tax rules…', 0.8);
  py.unpackArchive(await appZip, 'zip', { extractDir: '/app' });
  py.runPython("import sys; sys.path.insert(0, '/app')");
  bridge = py.pyimport('bridge');
  await bridge.start(vault ? py.toPy(vault) : undefined);
  say('Ready', 1);
  postMessage({ type: 'ready', storage });
}

const failed = error => postMessage({ type: 'failed', detail: String(error?.message || error) });
let up = false;
// When Python itself cannot be downloaded, its loader may neither finish nor say so. So every download of the start is watched.
const download = self.fetch.bind(self);
self.fetch = async (...request) => {
  try {
    const response = await download(...request);
    if (!response.ok && !up) failed(Error(`${response.status} ${new URL(response.url).pathname.split('/').pop()}`));
    return response;
  } catch (error) { if (!up) failed(error); throw error; }
};
const started = begin().then(() => { up = true; }, error => { failed(error); throw error; });

// The rest, while the page is already in use. Someone who asked their browser for less data gets each part only when it is needed.
started.then(async () => { if (!navigator.connection?.saveData) for (const group of LATER) await load(group).catch(() => {}); }, () => {});

async function answer({ id, method, path, query, headers, body }) {
  try {
    await started;
    if (!(await partsFor(path))) {
      const detail = new TextEncoder().encode(JSON.stringify({ detail: 'This part of the app could not be downloaded. Check your internet connection and try again.' })).buffer;
      return postMessage({ type: 'response', id, status: 503, headers: [['content-type', 'application/json']], body: detail }, [detail]);
    }
    const result = await bridge.handle(method, path, query, headers, new Uint8Array(body));
    let [status, outHeaders, outBody] = result.toJs();
    result.destroy();
    const change = bridge.vault_change();
    if (change !== undefined && change !== null) {
      const [bytes, isNew] = change.toJs(); change.destroy();
      // Answer only after the browser confirms the save, so "saved" on screen is true.
      try {
        await store('readwrite', s => bytes.length ? s.put(bytes, 'vault') : s.delete('vault'));
        bridge.vault_saved();
        postMessage({ type: 'saved', exists: bytes.length > 0 });
      } catch {
        // Only the request that made the change fails. Reading always works, above all "download backup",
        // which re-encrypts the vault and so looks like a change itself.
        if (isNew && method !== 'GET') {
          status = 507; outHeaders = [['content-type', 'application/json']];
          outBody = new TextEncoder().encode(JSON.stringify({ detail: 'This browser could not save your return (private window, or storage is full). Download an encrypted backup now so you don’t lose it.' }));
        }
      }
    }
    const buffer = outBody.slice().buffer;
    postMessage({ type: 'response', id, status, headers: outHeaders, body: buffer }, [buffer]);
  } catch (error) {
    postMessage({ type: 'response', id, error: String(error?.message || error) });
  }
}

// One request at a time, in order, as the vault expects.
onmessage = event => { queue = queue.then(() => answer(event.data)); };
