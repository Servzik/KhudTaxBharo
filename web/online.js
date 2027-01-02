'use strict';
// boot.js watches for lost scripts. If it is the one that was lost, this script, the last to run, steps in.
if (!window.KHUDTAXBHARO_ONLINE) {
  let again = false;
  try { again = !sessionStorage.getItem('taxorax-again'); if (again) sessionStorage.setItem('taxorax-again', 'yes'); } catch { /* private window */ }
  if (again) location.reload();
  else {
    document.getElementById('boot-text').textContent = 'Part of KhudTaxBharo did not arrive. Check your internet connection, then reload this page.';
    document.getElementById('boot-wait').hidden = false;
  }
  throw Error('boot.js did not arrive');
}
// What differs on screen in the online edition: where the vault lives, and how not to lose it.
(() => {
  const KEY = 'taxorax-backup';
  const safari = /^((?!chrome|chromium|crios|android|edg|fxios|firefox).)*safari/i.test(navigator.userAgent);
  const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
  const write = value => { try { localStorage.setItem(KEY, JSON.stringify(value)); } catch { /* private window */ } };
  const here = text => text.replace(/on this (computer|device)/g, 'in this browser').replace(/On this (computer|device)/g, 'In this browser');
  const losing = `Clearing your browsing data, or using a private window, deletes it${safari ? '. <strong>Safari also deletes it if you don’t visit for 7 days</strong>' : ''}.`;

  window.KHUDTAXBHARO_ONLINE.onSaved = exists => {
    write(exists ? { ...read(), changed: true } : {});
    if (exists) navigator.storage?.persist?.().catch(() => {});   // ask the browser not to clear it when space runs low
  };

  const baseDownload = download;
  download = async function (path, fallback) {
    await baseDownload(path, fallback);
    if (path === '/api/backup') { write({ at: new Date().toISOString(), changed: false }); render(); notice('Backup downloaded. Keep the file somewhere safe; it opens with your passphrase.'); }
  };

  const baseRestore = restoreBackup;
  restoreBackup = async function (event) {
    const had = state.session.exists;
    await baseRestore(event);
    if (!had && state.session.exists) write({ at: new Date().toISOString(), changed: false });   // the file just restored is the backup
  };

  const baseModal = modal;
  modal = function (title, body) { baseModal(here(title), here(body)); };

  const baseVault = openVault;
  openVault = function () {
    const exists = state.session.exists;
    baseVault();
    document.querySelector('#vault-form')?.insertAdjacentHTML('beforebegin', exists
      ? ''
      : `<div class="gentle-note vault-where"><strong>Where is it kept?</strong> In this browser, on this device, encrypted with your passphrase. It is never uploaded, so nobody else can open or recover it. ${losing} Download a backup after you enter your details.</div>${window.KHUDTAXBHARO_ONLINE.storage ? '' : '<div class="gentle-note vault-where warn"><strong>This browser is blocking storage.</strong> You can try the example, but a return can’t be saved here. Leave the private window or allow site data.</div>'}`);
  };

  const baseManage = manageReturns;
  manageReturns = function () {
    baseManage();
    const b = read();
    document.querySelector('.dialog-body')?.insertAdjacentHTML('beforeend', `<section class="vault-where boxed"><h3>Where your returns are kept</h3><p>In this browser, on this device, encrypted with your passphrase. They are never uploaded. ${losing}</p><p><strong>Last backup:</strong> ${b.at ? fmtDate(b.at.slice(0, 10)) + (b.changed ? ', with changes since then' : ', up to date') : 'never'}.</p><p class="muted small">To move to another device or to the desktop version, download a backup here and restore it there. To restore a backup in this browser, first delete the returns kept here.</p>${state.session.unlocked ? '<button class="btn compact danger" type="button" data-action="wipe">Delete everything kept here</button>' : ''}</section>`);
  };

  openRulesUpdate = async function () {
    const info = await json('/api/rules-update/' + state.data.profile.period);
    baseModal('Tax rules', `<p>Rules for <strong>${esc(info.label)}</strong> · version ${esc(info.version)} · last reviewed ${esc(info.last_source_review || '')}.</p><p>The online version always uses the latest published rules, so there is nothing to update here.</p><p class="field-note">To apply a change yourself before it is published, use the <a href="https://github.com/Servzik/KhudTaxBharo/releases/latest" target="_blank" rel="noopener noreferrer">desktop version</a>.</p><button class="btn primary" data-action="close">Got it</button>`);
  };

  const about = document.querySelector('.boot-intro');      // the part of the first page that search engines read, kept at the end of the home page
  const baseRender = render;
  render = function () {
    const was = state.data && window.KHUDTAXBHARO_ONLINE.before();
    baseRender();
    if (about && document.querySelector('.hero')) document.querySelector('.site-foot')?.before(about);
    document.querySelectorAll('[data-place]').forEach(box => {
      for (const node of box.childNodes) if (node.nodeType === Node.TEXT_NODE) node.nodeValue = here(node.nodeValue);
    });
    document.querySelector('.made-by')?.insertAdjacentHTML('beforeend', ' <a href="https://github.com/Servzik/KhudTaxBharo/releases/latest" target="_blank" rel="noopener noreferrer">Desktop version</a>');
    if (was) window.KHUDTAXBHARO_ONLINE.after(was);
    if (state.session?.unlocked && read().changed && screen !== 'questions') {
      document.querySelector('#notices')?.insertAdjacentHTML('afterbegin', `<div class="backup-bar" role="status"><span><strong>Your return is saved only in this browser.</strong> ${losing}</span><button class="btn compact" type="button" data-action="backup">Download backup</button></div>`);
    }
  };
})();
