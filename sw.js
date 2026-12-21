// مشكاة — service worker: يخلي التطبيق قابل للتثبيت ويشتغل بدون نت.
// - الصفحة دايماً تنجاب من الشبكة أولاً (عشان التحديثات توصل فوراً)، والنسخة المخزنة احتياط لما ينقطع النت.
// - مكتبات vendor والأيقونات تنحفظ من أول تثبيت، فالقارئ يفتح بدون نت.
// - ملفات /data (الرواة، الأحاديث، الكتب الكلاسيكية) تنحفظ أول ما تنفتح، وتتحدث بالخلفية لما يكون فيه نت.
// - الخطوط من Google تنحفظ أول ما تنحمل.
// ملفات الكتب نفسها والملاحظات ينحفظون في IndexedDB من الصفحة، مو هني.
// ما يلمس طلبات Supabase ولا /api.
// إذا تغيّر ملف في vendor، غيّر رقم SHELL_CACHE عشان ينحمل من جديد.
const SHELL_CACHE = 'meshkah-shell-v3';
const DATA_CACHE = 'meshkah-data-v1';
const FONT_CACHE = 'meshkah-fonts-v1';
const KEEP = [SHELL_CACHE, DATA_CACHE, FONT_CACHE];
const SHELL = ['/', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png', '/icons/favicon.png', '/icons/apple-touch-icon.png',
  '/vendor/pdf.min.js', '/vendor/pdf.worker.min.js', '/vendor/jszip.min.js', '/vendor/supabase.js', '/privacy.html'];
const FONT_HOSTS = ['fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', (e) => {
  // كل ملف لحاله: لو واحد فشل، الباقي ينحفظ
  e.waitUntil(caches.open(SHELL_CACHE).then((c) => Promise.all(SHELL.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => {})))));
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => !KEEP.includes(k)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function cacheFirst(req, name) {
  return caches.match(req).then((hit) => hit || fetch(req).then((res) => {
    if (res.ok || res.type === 'opaque') { const copy = res.clone(); caches.open(name).then((c) => c.put(req, copy)); }
    return res;
  }));
}
function staleWhileRevalidate(req, name, e) {
  return caches.open(name).then((c) => c.match(req).then((hit) => {
    const net = fetch(req).then((res) => { if (res.ok || res.type === 'opaque') c.put(req, res.clone()); return res; });
    if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
    return net;
  }));
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  if (FONT_HOSTS.includes(url.hostname)) {
    e.respondWith(url.hostname === 'fonts.gstatic.com' ? cacheFirst(req, FONT_CACHE) : staleWhileRevalidate(req, FONT_CACHE, e));
    return;
  }
  if (url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req, { cache: 'no-store' }) // دايماً آخر نسخة من الصفحة، مو نسخة كاش المتصفح
        .then((res) => {
          if (res.ok && url.pathname === '/') { const copy = res.clone(); caches.open(SHELL_CACHE).then((c) => c.put('/', copy)); }
          return res;
        })
        .catch(() => caches.match(url.pathname === '/privacy.html' ? '/privacy.html' : '/'))
    );
    return;
  }

  if (SHELL.includes(url.pathname) || url.pathname.startsWith('/vendor/') || url.pathname.startsWith('/icons/')) {
    e.respondWith(cacheFirst(req, SHELL_CACHE));
    return;
  }
  if (url.pathname.startsWith('/data/') && !url.search) {
    e.respondWith(staleWhileRevalidate(req, DATA_CACHE, e));
  }
});
