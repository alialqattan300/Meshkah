// اختبار بحث الأبيات بدون قاعدة البيانات: npm run test:verse
// يتأكد إن الصفحة تلقى مكان البيت في نص الصفحة (بالضبط، وبكلمة غلط، وبين الشطرين، وبالحروف الشعبية).
import fs from 'fs';
const html = fs.readFileSync(new URL('../../index.html', import.meta.url), 'utf8');
const core = html.slice(html.indexOf('/* ================= Arabic normalisation'), html.indexOf('const PREF = '));
const vs = html.slice(html.indexOf('/* ================= بحث الأبيات'), html.indexOf('function markRange('));
const api = new Function(core + vs + '; return { verseLocate, verseLines };')();

const pages = {
  openiti: 'البحر : طويل 1\n% ملوك بني العباس في الكتب سبعة % ولم تأتنا عن ثامن لهم كتب % 6\n% كذلك أهل الكهف في الكهف سبعة % خيار إذا عدوا ، وثامنهم كلب % 7\n% وإني لأعلي كلبهم عنك رفعة % لأنك ذو ذنب وليس له ذنب % 8',
  converted: 'مقدمة القصيدة\nقِفا نَبْكِ مِنْ ذِكْرى حَبيبٍ ومَنْزِلِ ||| بِسِقْطِ اللِّوى بَيْنَ الدَّخولِ فَحَوْمَلِ\nسطر بعده',
  folk: 'زينب لفت يم حسين لاچن قابعه بالهم\nتنادي يا خويه اشلون انا\n* * *',
  prose: 'كلام طويل '.repeat(60) + 'وأنشد يقول: كذلك أهل الكهف في الكهف سبعة خيار إذا عدوا وثامنهم كلب ثم قال ' + 'كلام '.repeat(80),
};
const cases = [
  ['openiti', 'خيار إذا عدوا وثامنهم كلب', true, 'خيار'],
  ['openiti', 'في الكهف سبعة خيار اذا', true, 'في الكهف'],          // بين الشطرين
  ['openiti', 'كذلك اهل الكهف في الغار سبعة', false, 'كذلك'],     // كلمة غلط
  ['converted', 'قفا نبك من ذكرى حبيب ومنزل', true, 'قِفا'],
  ['converted', 'حبيب ومنزل بسقط اللوى', true, 'حَبيبٍ'],
  ['folk', 'لاكن قابعه بالهم', true, 'لاچن'],                     // چ = ك
  ['folk', 'زينب لفت يم حسين', true, 'زينب'],
  ['prose', 'خيار اذا عدوا وثامنهم كلب', true, 'خيار'],
  ['openiti', 'قفا نبك من ذكرى حبيب', null],                       // مو في الصفحة
];
let bad = 0;
for (const [pg, q, exact, starts] of cases) {
  const t = pages[pg], loc = api.verseLocate(t, q);
  let ok = exact === null ? !loc : !!loc && loc.exact === exact && t.slice(loc.a).startsWith(starts);
  if (ok && loc) { const ls = api.verseLines(t, loc); ok = ls.length > 0 && ls.some(l => !l.ctx && l.s <= loc.a && l.e >= loc.z) && ls.every(l => l.e - l.s <= 400); }
  if (!ok) bad++;
  console.log(`${ok ? '✓' : '✗'} ${pg}: ${q}${loc ? ` → «${t.slice(loc.a, loc.z)}»${loc.exact ? '' : ' (قريب)'}` : ' → ما لقاه'}`);
}
console.log(`بحث الأبيات: ${cases.length - bad}/${cases.length}`);
process.exit(bad ? 1 : 0);
