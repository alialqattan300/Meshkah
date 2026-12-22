// Tests small pure helpers of the home page in index.html: how each book's cover gets its own look.
import { readFileSync } from 'node:fs';
import assert from 'node:assert/strict';

const html = readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const slice = (from, to) => html.slice(html.indexOf(from), html.indexOf(to));
const coverSrc = slice('function coverHash', 'function coverLetter');
const { coverLook, shiftHex } = new Function(coverSrc + '\nreturn { coverLook, shiftHex };')();

let pass = 0;
const t = (name, fn) => { fn(); pass++; console.log('ok', name); };
const hsl = hex => {
  const n = parseInt(hex.slice(1), 16), r = (n >> 16 & 255) / 255, g = (n >> 8 & 255) / 255, b = (n & 255) / 255;
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), d = mx - mn;
  let h = 0; if (d) h = mx === r ? ((g - b) / d + 6) % 6 : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return { h: h * 60, l: (mx + mn) / 2 };
};
const RIJAL = ['#3e2d52', '#4a3662', '#332545'];
const titles = ['رجال النجاشي', 'رجال الطوسي', 'الفهرست', 'اختيار معرفة الرجال', 'خلاصة الأقوال', 'رجال ابن داود', 'معجم رجال الحديث', 'تنقيح المقال', 'جامع الرواة', 'قاموس الرجال'];

t('the same title always gets the same look', () => {
  assert.deepEqual(coverLook('رجال النجاشي', RIJAL), coverLook('رجال النجاشي', RIJAL));
});
t('books of one section do not all look the same', () => {
  const looks = titles.map(x => JSON.stringify(coverLook(x, RIJAL)));
  assert.ok(new Set(looks).size >= 8, `only ${new Set(looks).size} different looks`);
  assert.ok(new Set(titles.map(x => coverLook(x, RIJAL).c)).size >= 6);
  assert.ok(new Set(titles.map(x => coverLook(x, RIJAL).orn)).size >= 3);
});
t('the colour stays close to the section palette', () => {
  const base = RIJAL.map(hsl);
  for (const x of titles) {
    const c = hsl(coverLook(x, RIJAL).c);
    const near = base.some(p => Math.min(Math.abs(p.h - c.h), 360 - Math.abs(p.h - c.h)) <= 17);
    assert.ok(near, `${x}: hue ${c.h.toFixed(0)} drifted away from the section`);
    assert.ok(c.l >= 0.12 && c.l <= 0.42, `${x}: lightness ${c.l} makes the title hard to read`);
  }
});
t('shiftHex keeps a colour when nothing moves', () => {
  assert.equal(shiftHex('#3e2d52', 0, 0), '#3e2d52');
  assert.match(shiftHex('#1c4f3f', 12, -0.05), /^#[0-9a-f]{6}$/);
});
console.log(`\n${pass} passed`);
