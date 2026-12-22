// Tests the library-wide search under the top search box (libTextRun / libTextShow in index.html)
// against the live Supabase project, with the guest (anon) key and a tiny stand-in for the page.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert(i > 0 && j > i, a); return html.slice(i, j); };
const SB_URL = html.match(/SB_URL = '([^']+)'/)[1], SB_KEY = html.match(/SB_KEY = '([^']+)'/)[1];

// a minimal DOM: elements keep their children; text() flattens them
class N { constructor(tag, attrs = {}) { this.tag = tag; this.attrs = attrs; this.kids = []; this.hidden = false; if (attrs.text) this.kids.push(attrs.text); }
  append(...k) { for (const x of k.flat()) if (x != null && x !== false) this.kids.push(x); }
  set textContent(v) { this.kids = v ? [v] : []; }
  text() { return this.kids.map(k => typeof k === 'string' ? k : k.text()).join(''); }
  all(tag) { return this.kids.flatMap(k => typeof k === 'string' ? [] : [...(k.tag === tag ? [k] : []), ...k.all(tag)]); } }
const el = (tag, attrs, ...kids) => { const n = new N(tag, attrs || {}); n.append(...kids); return n; };
const box = new N('section');
const $ = s => { assert.equal(s, '#libText'); return box; };
const rpc = async (fn, args) => {
  const r = await fetch(`${SB_URL}/rest/v1/rpc/${fn}`, { method: 'POST', headers: { apikey: SB_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify(args) });
  const data = await r.json(); return r.ok ? { data } : { error: data };
};
const opened = [];
const code = cut('const num = n', '\n') + '\n' + cut('const AR_NOUN', '\n}\n') + '\n}\n' + cut('const DIAC', 'function normMap') + cut('function normMap', '\n}\n') + '\n}\n'
  + cut('var LT = {', '/* Home («الكل» with no search)');
const api = new Function('el', '$', 'sb', 'S', 'hadIndex', 'hadName', 'hadNum', 'catOf', 'errText', 'hadOpen', 'openBook', 'HSR', 'hadSearchOpen', 'hadSearchRun',
  code + '\nreturn { libTextRun, libTextOn, LT };')(
  el, $, { rpc }, { offline: false, books: { get: id => ({ id, title: 'كتاب ' + id }) } }, async () => {}, b => b,
  n => String(n), () => '', e => String(e && e.message || e), id => opened.push(['had', id]), (id, at) => opened.push(['book', id, at]),
  {}, () => {}, () => {});

let pass = 0;
const t = async (name, fn) => { await fn(); pass++; console.log('ok', name); };

await t('short or empty text does not search', async () => {
  assert.equal(api.libTextOn(''), false); assert.equal(api.libTextOn('ab'.slice(0, 1)), false); assert.equal(api.libTextOn('صب'), false);
  assert.equal(api.libTextOn('الصبر'), true); assert.equal(api.libTextOn('بر الوالدين'), true);
  await api.libTextRun(''); assert.equal(box.hidden, true);
});
await t('one word finds hadiths and asks for two words for the pages', async () => {
  await api.libTextRun('الصبر');
  assert.equal(api.LT.err, ''); assert.equal(box.hidden, false);
  assert(api.LT.hadTotal > 0 && api.LT.had.length > 0, 'hadiths');
  const s = box.text(); assert(s.includes('في الأحاديث') && s.includes('اكتب كلمتين أو أكثر'), s.slice(0, 300));
  assert(box.all('mark').length > 0, 'the word is marked');
});
await t('a phrase finds pages with the words in order', async () => {
  await api.libTextRun('بر الوالدين');
  assert.equal(api.LT.err, ''); assert.equal(api.LT.pagesErr, ''); assert(api.LT.pages.length > 0 && api.LT.pagesTotal > 0);
  assert(box.text().includes('في صفحات الكتب'));
  const marks = box.all('mark').map(m => m.text());
  assert(marks.some(m => /الوالدين/.test(m)), marks.join(' | '));
});
await t('tapping a result opens it', async () => {
  const btns = box.all('button').filter(b => b.attrs.class === 'hv-src');
  btns[0].attrs.onclick(); btns.at(-1).attrs.onclick();
  assert.equal(opened[0][0], 'had'); assert.equal(opened[1][0], 'book'); assert.ok(opened[1][2].u != null);
});
await t('a newer search wins over an older one', async () => {
  const a = api.libTextRun('الصبر'), b = api.libTextRun('بر الوالدين'); await Promise.all([a, b]);
  assert.equal(api.LT.q, 'بر الوالدين');
});
console.log(`${pass} passed`);
