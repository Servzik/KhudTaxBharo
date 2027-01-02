'use strict';
// Run by tools/build_web.py with Node.js. It draws the home page with the app's own code, so the online edition can show it
// at once while the tax engine is still being downloaded. There is no second copy of the page to keep in step.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const { folder, scripts, session, home, tax } = JSON.parse(fs.readFileSync(0, 'utf8'));

// The page does not exist here. Whatever the scripts ask of it while they load is answered with "nothing".
const nothing = new Proxy(function () {}, { get: (_, key) => key === Symbol.toPrimitive ? () => '' : nothing, apply: () => nothing, construct: () => nothing, set: () => true });
const context = vm.createContext({
  document: nothing, location: { search: '', href: '', pathname: '/' }, navigator: { userAgent: '' }, localStorage: { getItem: () => null, setItem() {}, removeItem() {} }, MutationObserver: class { observe() {} },
  Node: {}, NodeFilter: {}, Event: class {}, URL, URLSearchParams, Intl, structuredClone, console, fetch: () => new Promise(() => {}),
  setTimeout: () => 0, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, requestAnimationFrame: () => 0, addEventListener() {}, matchMedia: () => nothing, scrollTo() {},
});
context.window = context.globalThis = context;
for (const name of scripts) vm.runInContext(fs.readFileSync(path.join(folder, name), 'utf8'), context, { filename: name });
Object.assign(context, { given: { session, home, tax } });
process.stdout.write(vm.runInContext(`(() => {
  state.session = given.session; state.returns = []; adopt(given.home); state.result.plan.deadline = null;      // a count of days would be wrong by tomorrow
  const named = html => html.replace(/>([^<]+)</g, (_, text) => '>' + lawText(text) + '<');      // the form and section names of the year, as on the live page
  const draw = exists => { state.session.exists = exists; return named(watermarks(true) + topBar(true) + '<main id="main" tabindex="-1">' + welcomeView() + '</main>'); };
  return JSON.stringify({ first: draw(false), returning: draw(true), tax: quickOut(given.tax) });
})()`, context));
