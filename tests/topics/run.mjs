// Tests the ready topics (data/hadith/topics.json) and the «مواضيع مقترحة» of the home page: every topic has
// chapters and narrations. Uses the functions in index.html and the live Supabase project with the guest key.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const root = new URL('../../', import.meta.url), read = f => readFileSync(new URL(f, root), 'utf8');
const html = read('index.html'), data = f => JSON.parse(read('data/hadith/' + f));
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert(i > 0 && j > i, a); return html.slice(i, j); };
const SB_URL = html.match(/SB_URL = '([^']+)'/)[1], SB_KEY = html.match(/SB_KEY = '([^']+)'/)[1];
const topics = data('topics.json'), names = Object.keys(topics), chapters = data('chapters.json'), rows = [];
for (const [b, list] of Object.entries(chapters)) for (const c of list) rows.push({ b, v: c[0], i0: c[1], i1: c[2], t: c[3], w: null });
const { norm, hadChapters, hadTopicTerms, topicsOfDay, HOME_TOPICS } = new Function('HTP', 'localStorage', 'AI',
  cut('const DIAC', 'function normMap') + cut('const HOME_TOPICS', 'async function openTopic') + cut('// the forms a word can take in a chapter title', 'async function hadTopicRun')
  + '\nreturn { norm, hadChapters, hadTopicTerms, topicsOfDay, HOME_TOPICS };')(
  { rows, topics, same: data('homographs.json'), made: new Map() }, { getItem: () => null, setItem() {} }, { json() { throw new Error('a ready topic must not ask Claude'); } });
const clean = p => p.split(/\s+/).map(w => [norm(w), w.endsWith('*')]).filter(([w]) => w.length > 1).map(([w, any]) => w + (any ? '*' : '')).join(' '); // as in hadTopicRun
const find = async (spans, phrases) => {
  for (let k = 0; ; k++) {
    const r = await fetch(`${SB_URL}/rest/v1/rpc/midad_hadith_topic`, { method: 'POST', headers: { apikey: SB_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ spans, phrases, books: null, lim: 30, off: 0 }) });
    const j = await r.json(); if (r.ok) return j; if (k === 2) throw new Error(JSON.stringify(j));
  }
};
const titles = async q => { const x = await hadTopicTerms(q), m = x.senses[x.pick]; return { m, ch: hadChapters(m.t, m.e) }; };

let pass = 0;
const t = async (name, fn) => { await fn(); pass++; console.log('ok', name); };

await t('every topic comes up on the home page before one repeats much', () => {
  const seen = new Set();
  for (let d = 0; d < Math.ceil(names.length / HOME_TOPICS); d++) {
    const day = topicsOfDay(names, 20000 + d); assert.equal(new Set(day).size, HOME_TOPICS); assert(day.every(x => topics[x]));
    day.forEach(x => seen.add(x));
  }
  assert.equal(seen.size, names.length);
  assert.deepEqual(topicsOfDay(names, 20815), topicsOfDay(names, 20815));
  assert.deepEqual(topicsOfDay(['أ', 'ب'], 5), ['أ', 'ب']);
});
await t('a topic is found by its own name before another topic’s wording', async () => {
  assert.deepEqual((await titles('ليلة القدر')).m.t, topics['ليلة القدر'].t);
  assert.equal((await titles('عقوق الوالدين')).m.t[1], topics['بر الوالدين'].t[0]);
});
await t('«الحلم» is patience, not coming of age or a tick', async () => {
  const { ch } = await titles('الحلم'); assert(ch.some(c => norm(c.t) === 'باب الحلم'));
  assert(!ch.some(c => /يبلغ الحلم|بلغ الحلم|القراد/.test(norm(c.t))), ch.map(c => c.t).join(' | '));
});
await t('whole chapter titles in the data exist', () => {
  const all = new Set(rows.map(r => norm(r.t)));
  for (const [n, d] of Object.entries(topics)) for (const e of d.e || []) assert(all.has(norm(e)), `${n}: ${e}`);
});
await t(`all ${names.length} topics have chapters and narrations`, async () => {
  const left = [...names], bad = [];
  await Promise.all([1, 2, 3].map(async () => {
    for (let n; (n = left.shift());) {
      const { m, ch } = await titles(n), phrases = [...new Set(m.p.map(clean).filter(Boolean))].slice(0, 40);
      const got = await find(ch.slice(0, 800).map(c => [c.b, c.v, c.i0, c.i1]), phrases).catch(e => { bad.push(`${n}: ${e.message}`); return null; });
      if (got && !(ch.length && got.length && Number(got[0].in_ch) > 0)) bad.push(`${n}: ${ch.length} chapters, ${got.length} narrations`);
    }
  }));
  assert.deepEqual(bad, []);
});
console.log(`\n${pass} passed`);
