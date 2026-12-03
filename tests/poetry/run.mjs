// اختبار ميزان الشعر بدون Claude: npm run test:poetry
// 1) كل تفعيلة وزحاف بجدول FEET لازم تنعرف بكل وزن (لازم كلها تنجح).
// 2) أبيات دروس الأوزان الشعبية (lessons.json) بكتابتها العروضية: كم بيت يركب على وزنه بالضبط.
import fs from 'fs';
const html = fs.readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const src = html.slice(html.indexOf('/* ================= poetry scale'), html.indexOf('/* ---- الصوت'));
const api = new Function(`const $=()=>({addEventListener(){}}); const el=()=>({}); const num=x=>x;` + src + '; return {FEET, meterForms, matchForm, scanPoem, feetOf};')();

let bad = 0, n = 0;
for (const f of api.meterForms()) {
  const base = f.slots.map(s => api.FEET[s].find(v => ['سالمة', 'ترفيل', 'تسبيغ', 'كف', 'قطع', 'وقف'].includes(v[2])) || api.FEET[s][0]);
  f.slots.forEach((slot, i) => api.FEET[slot].forEach(v => {
    if ((v[3] === 1 && i !== f.slots.length - 1) || (v[3] === 2 && i !== 0 && f.kind !== 'شعبي')) return;
    const parts = base.map(b => b[0]); parts[i] = v[0]; n++;
    const r = api.matchForm(parts.join(''), f, null);
    if (!r || r.edits) { bad++; console.log(`✗ ${f.name} ${f.kind}: تفعيلة ${i + 1} ${v[1]} (${v[2]})`); }
  }));
}
console.log(`التفعيلات والزحافات: ${n - bad}/${n}`);

const cases = JSON.parse(fs.readFileSync(new URL('./lessons.json', import.meta.url), 'utf8'));
let good = 0;
for (const t of cases) {
  const verses = [{ halves: t.h.map(x => ({ text: '', arudi: x[0], alts: x.slice(1) })) }];
  const fx = api.scanPoem(verses, 'شعبي', t.want + '|شعبي')[0], ok = fx && fx.edits === 0; good += !!ok;
  console.log(`${ok ? '✓' : '✗'} ${t.want}: ${t.src}${ok ? '' : ` (فرق ${fx ? fx.edits : '؟'})`}`);
  if (fx && !ok) fx.plan.forEach(p => p.parts.forEach(pt => console.log('    ' + api.feetOf(pt, p.f).map(x => `${x.seg}=${x.tafeela}${x.ok ? '' : ' ✗'}`).join(' | '))));
}
console.log(`أبيات الدروس على وزنها بالضبط: ${good}/${cases.length}`);
process.exit(bad ? 1 : 0);
