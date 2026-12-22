// Tests the item-by-item merge that keeps notes the same on every device (mergeState in index.html).
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const start = html.indexOf('const SYNC_LISTS');
const end = html.indexOf('function forget(');
const hasNewer = new Function(html.slice(start, end) + '\nreturn hasNewer;')();
const mergeState = new Function(html.slice(start, end) + '\nreturn mergeState;')();

const hl = (id, at, extra = {}) => ({ id, at, u: 0, text: id, ...extra });
let pass = 0;
const t = (name, fn) => { fn(); pass++; console.log('ok', name); };

t('notes added on two devices both stay', () => {
  const a = { highlights: [hl('a1', 1)], bookmarks: [{ id: 'm1', at: 1 }], updatedAt: 10 };
  const b = { highlights: [hl('b1', 2)], bookmarks: [], updatedAt: 20 };
  const m = mergeState(a, b);
  assert.deepEqual(m.highlights.map(x => x.id), ['a1', 'b1']);
  assert.deepEqual(m.bookmarks.map(x => x.id), ['m1']);
});
t('a removed note does not come back from the other device', () => {
  const a = { highlights: [hl('a1', 1), hl('a2', 2)], updatedAt: 10 };
  const b = { highlights: [hl('a1', 1)], gone: { a2: 30 }, updatedAt: 30 };
  assert.deepEqual(mergeState(a, b).highlights.map(x => x.id), ['a1']);
  assert.deepEqual(mergeState(b, a).highlights.map(x => x.id), ['a1']);
});
t('the newer edit of the same note wins', () => {
  const a = { highlights: [hl('a1', 1, { note: 'old', mt: 5 })], updatedAt: 40 };
  const b = { highlights: [hl('a1', 1, { note: 'new', mt: 9 })], updatedAt: 10 };
  assert.equal(mergeState(a, b).highlights[0].note, 'new');
  assert.equal(mergeState(b, a).highlights[0].note, 'new');
});
t('the reading place comes from the device that read last', () => {
  const a = { pos: { u: 3, f: 0 }, progress: 0.1, lastRead: 100, updatedAt: 500 };
  const b = { pos: { u: 9, f: 0.5 }, progress: 0.4, lastRead: 200, updatedAt: 50 };
  const m = mergeState(a, b);
  assert.deepEqual(m.pos, { u: 9, f: 0.5 }); assert.equal(m.progress, 0.4); assert.equal(m.lastRead, 200);
});
t('old states without the new fields still merge', () => {
  const m = mergeState({ bookmarks: [{ id: 'x', at: 1 }] }, { title: 'كتاب', updatedAt: 3 });
  assert.equal(m.title, 'كتاب'); assert.deepEqual(m.bookmarks.map(x => x.id), ['x']); assert.deepEqual(m.highlights, []);
});
t('merging is the same in either order', () => {
  const a = { highlights: [hl('a', 1), hl('c', 3, { mt: 8, note: 'A' })], gone: { z: 1 }, lastRead: 5, pos: { u: 1 }, updatedAt: 7 };
  const b = { highlights: [hl('b', 2), hl('c', 3, { mt: 4, note: 'B' }), hl('z', 0)], lastRead: 6, pos: { u: 2 }, updatedAt: 9 };
  const x = mergeState(a, b), y = mergeState(b, a);
  assert.deepEqual(x.highlights, y.highlights); assert.deepEqual(x.pos, y.pos); assert.deepEqual(x.gone, y.gone);
});
t('a change saved only on this device is noticed even in the same millisecond', () => {
  const cloud = { bookmarks: [{ id: 'a', at: 1 }], updatedAt: 5 };
  assert.equal(hasNewer({ bookmarks: [{ id: 'a', at: 1 }, { id: 'b', at: 5 }], updatedAt: 5 }, cloud), true);
  assert.equal(hasNewer({ bookmarks: [], gone: { a: 5 }, updatedAt: 5 }, cloud), true);
  assert.equal(hasNewer({ bookmarks: [{ id: 'a', at: 1 }], updatedAt: 5 }, cloud), false);
});
t('the page label shown on the home page goes with the reading place', () => {
  const a = { pos: { u: 3 }, posLabel: 'صفحة ٤ من ٩', lastRead: 100, updatedAt: 500 };
  const b = { pos: { u: 8 }, posLabel: 'صفحة ٩ من ٩', lastRead: 200, updatedAt: 50 };
  assert.equal(mergeState(a, b).posLabel, 'صفحة ٩ من ٩');
  assert.equal(mergeState(a, { pos: { u: 1 }, lastRead: 300, updatedAt: 1 }).posLabel, undefined);
});
t('a book taken off «كمّل القراءة» stays off on the other device', () => {
  const a = { lastRead: 100, updatedAt: 900 };
  const b = { lastRead: 100, hide: { on: true, at: 200 }, updatedAt: 300 };
  assert.deepEqual(mergeState(a, b).hide, { on: true, at: 200 });
  assert.deepEqual(mergeState(b, a).hide, { on: true, at: 200 });
});
t('«تراجع» (a newer put-back) wins over the removal', () => {
  const a = { hide: { on: true, at: 200 }, updatedAt: 900 };
  const b = { hide: { on: false, at: 250 }, updatedAt: 100 };
  assert.deepEqual(mergeState(a, b).hide, { on: false, at: 250 });
  assert.deepEqual(mergeState(b, a).hide, { on: false, at: 250 });
});
t('states without the mark merge without one', () => {
  assert.equal('hide' in mergeState({ updatedAt: 1 }, { updatedAt: 2 }), false);
  assert.equal('hide' in mergeState({ hide: 'junk', updatedAt: 1 }, { updatedAt: 2 }), false);
});
t('a removal made only on this device is noticed', () => {
  assert.equal(hasNewer({ hide: { on: true, at: 5 }, updatedAt: 5 }, { updatedAt: 5 }), true);
  assert.equal(hasNewer({ hide: { on: true, at: 5 } }, { hide: { on: true, at: 5 } }), false);
});
console.log(`\n${pass} passed`);
