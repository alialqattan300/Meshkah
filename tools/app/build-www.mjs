// مشكاة — يجهّز مجلد www للتطبيق (Capacitor) من ملفات الموقع.
// ملفات الواجهة (الصفحة، vendor، الأيقونات، فيديو الشرح) تنحط داخل التطبيق نفسه، فيفتح بدون نت.
// ملفات /data و /api ما تنحط فيه: التطبيق يجيبها من الموقع (MESHKAH_REMOTE في index.html)،
// فالكتب والأحاديث الجديدة توصل بدون تحديث التطبيق.
// الاستخدام: npm run app:sync   (يبني www وبعدين npx cap sync)
import { cpSync, mkdirSync, rmSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const out = join(root, 'www');
const ITEMS = ['index.html', 'privacy.html', 'support.html', 'manifest.webmanifest', 'icons', 'vendor', 'media'];

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
for (const item of ITEMS) {
  const src = join(root, item);
  if (!existsSync(src)) throw new Error(`ملف ناقص: ${item}`);
  cpSync(src, join(out, item), { recursive: true });
}
console.log('www جاهز:', ITEMS.join('، '));
