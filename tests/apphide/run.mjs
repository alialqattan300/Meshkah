// The store app's list of hidden books in index.html (APP_HIDE) must match /data/app-hidden.json,
// name only books that exist, and hide only in the app (window.MESHKAH_NATIVE).
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
const root = new URL('../../', import.meta.url);
const html = readFileSync(new URL('index.html', root), 'utf8');
const file = JSON.parse(readFileSync(new URL('data/app-hidden.json', root), 'utf8'));
const idx = JSON.parse(readFileSync(new URL('data/classics/index.json', root), 'utf8'));
let fail = 0;
const ok = (c, m) => { console.log((c ? 'ok   ' : 'FAIL ') + m); if (!c) fail++; };

const start = html.indexOf('var APP_HIDE ='), end = html.indexOf('if (window.MESHKAH_NATIVE) fetch(\'/data/app-hidden.json\')');
ok(start > 0 && end > start, 'APP_HIDE block found');
const code = html.slice(start, end);
const run = native => { const c = { window: { MESHKAH_NATIVE: native } }; vm.runInNewContext(code + ';this.APP_HIDE=APP_HIDE;this.appHidden=appHidden;', c); return c; };
const app = run(true), web = run(false);
const same = (a, b) => a.size === b.length && b.every(x => a.has(x));
ok(same(app.APP_HIDE.cls, file.cls), `cls list matches data/app-hidden.json (${file.cls.length})`);
ok(same(app.APP_HIDE.ids, file.ids), `ids list matches data/app-hidden.json (${file.ids.length})`);
const books = new Set(idx.vols.map(v => v.book));
const missing = file.cls.filter(b => !books.has(b));
ok(!missing.length, 'every hidden book is in classics/index.json' + (missing.length ? ': ' + missing.join(', ') : ''));
ok(app.appHidden('cls-minhaj_khoei-v001') && app.appHidden('cls-mujam_khoei-v024'), 'hides a hidden book in the app');
ok(!app.appHidden('cls-kafi-v001') && !app.appHidden('bihar-v001') && !app.appHidden('cls-wasail-v030'), 'keeps the other books in the app');
ok(app.appHidden(file.ids[0]), 'hides a listed library id in the app');
ok(!web.appHidden('cls-minhaj_khoei-v001') && !web.appHidden(file.ids[0]), 'hides nothing on the website');
ok(!app.appHidden('') && !app.appHidden(null), 'no id, nothing hidden');
console.log(fail ? `${fail} failed` : 'all passed');
process.exit(fail ? 1 : 0);
