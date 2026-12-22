// Tests the «نظّف نص الكتب» edits (clnBook in index.html) on data/cleanup/openiti-2026-12-22.json.
// With CLEAN_ORIG=<folder of original book JSON> and CLEAN_NEW=<folder of the cleaner's output> it checks every book:
// the edits must turn each original into exactly the output of tools/classics/clean_text.py.
import { readFileSync, existsSync } from 'node:fs';
import assert from 'node:assert/strict';
const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const cut = (a, b) => { const i = html.indexOf(a), j = html.indexOf(b, i); assert(i > 0 && j > i, a); return html.slice(i, j); };
const api = new Function(cut('async function clnHash', '// still the original file') + cut('// the cleaned book as a JSON string', 'function cleanRender') + '\nreturn { clnHash, clnApply, clnBook };')();
const data = JSON.parse(readFileSync(new URL('../../data/cleanup/openiti-2026-12-22.json', import.meta.url), 'utf8'));
const data2 = JSON.parse(readFileSync(new URL('../../data/cleanup/openiti-2026-12-22b.json', import.meta.url), 'utf8'));
let pass = 0; const t = async (name, fn) => { await fn(); pass++; console.log('ok', name); };

await t('edits apply in order', async () => {
  assert.equal(api.clnApply('abcdef', [[1, 2, ''], [3, 5, 'XY']]), 'acXYf');
  assert.equal(await api.clnHash('x'), '2d711642b726b044');
});
await t('a page that is not the original is left alone', async () => {
  const x = { id: 'b0', pages: [[0, await api.clnHash('<p>a</p>'), await api.clnHash('<p></p>'), [[3, 4, '']]]] };
  assert.equal(await api.clnBook(x, JSON.stringify({ chapters: [{ html: '<p>b</p>' }] })), null);
  const out = JSON.parse(await api.clnBook(x, JSON.stringify({ chapters: [{ html: '<p>a</p>' }] })));
  assert.equal(out.chapters[0].html, '<p></p>');
});
await t('the edit list is well formed', async () => {
  assert.equal(data.books.length, 107);
  for (const b of data.books) { assert.match(b.id, /^b[0-9a-f]{24}$/); assert.equal(b.path, b.id + '.json'); assert(b.pages.length); }
});
await t('the second list is well formed', async () => {
  const ids = new Set(data.books.map(b => b.id));
  assert.equal(data2.books.length, 5);
  for (const b of data2.books) {
    assert.match(b.id, /^b[0-9a-f]{24}$/); assert(b.pages.length);
    // a book of the first list goes on from its cleaned file; any other book from its original
    assert.equal(b.path, ids.has(b.id) ? b.id + '.r2.json' : b.id + '.json');
    assert.equal(b.out, ids.has(b.id) ? b.id + '.r3.json' : b.id + '.r2.json');
  }
  assert.equal(data2.reindex.length, 16);
  for (const x of data2.reindex) { assert(ids.has(x.id), x.id); assert.equal(x.path, x.id + '.r2.json'); assert(x.title); }
});
// CLEAN2_CUR=<folder of the books' current files> and CLEAN2_NEW=<folder of the expected result, by out name>
if (process.env.CLEAN2_CUR && existsSync(process.env.CLEAN2_CUR)) await t('the second list removes every leftover marker', async () => {
  for (const b of data2.books) {
    const out = await api.clnBook(b, readFileSync(`${process.env.CLEAN2_CUR}/${b.path}`, 'utf8'));
    assert(out, b.id);
    assert.doesNotMatch(out, /&amp;lt;\/?(tl[0-9٠-٩]|\/? ?لغة)/);
    assert.deepEqual(JSON.parse(out), JSON.parse(readFileSync(`${process.env.CLEAN2_NEW}/${b.out}`, 'utf8')));
  }
});
const ORIG = process.env.CLEAN_ORIG, NEW = process.env.CLEAN_NEW;
if (ORIG && NEW && existsSync(ORIG)) await t('every book becomes exactly the cleaner output', async () => {
  for (const b of data.books) {
    const out = await api.clnBook(b, readFileSync(`${ORIG}/${b.path}`, 'utf8'));
    assert(out, b.id);
    const got = JSON.parse(out), want = JSON.parse(readFileSync(`${NEW}/${b.path}`, 'utf8'));
    assert.equal(got.chapters.length, want.chapters.length);
    got.chapters.forEach((c, u) => assert.equal(c.html, want.chapters[u].html, `${b.id} page ${u}`));
    const orig = JSON.parse(readFileSync(`${ORIG}/${b.path}`, 'utf8'));
    for (const k of Object.keys(orig)) if (k !== 'chapters') assert.deepEqual(got[k], orig[k], `${b.id} ${k}`);
  }
});
console.log(`${pass} passed`);
