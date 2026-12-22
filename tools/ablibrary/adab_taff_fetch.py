"""Fetch ablibrary.net pages of أدب الطف (books 8448-8457) and keep only the articleBody div."""
import sys, os, time, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]
BOOKS = {8448:351, 8449:341, 8450:318, 8451:348, 8452:383, 8453:336, 8454:328, 8455:352, 8456:368, 8457:320}
UA = 'Mozilla/5.0 (compatible; library-reader)'
def body(h):
    i = h.find('itemProp="articleBody"')
    if i < 0: return None
    j = h.find('<nav aria-label="صفحات الكتاب"', i)
    return h[i:j if j > 0 else i + 200000]
def get(b, p):
    fn = os.path.join(OUT, f'{b}-{p:03d}.html')
    if os.path.exists(fn) and os.path.getsize(fn) > 0: return 'skip'
    for t in range(4):
        try:
            req = urllib.request.Request(f'https://ablibrary.net/book_content/b/{b}/{p}', headers={'User-Agent': UA})
            h = urllib.request.urlopen(req, timeout=40).read().decode('utf-8')
            x = body(h)
            if x is None: raise ValueError('no body')
            open(fn + '.tmp', 'w', encoding='utf-8').write(x); os.replace(fn + '.tmp', fn)
            return 'ok'
        except Exception as e:
            err = e; time.sleep(3 * (t + 1))
    return f'fail {err}'
jobs = [(b, p) for b, n in BOOKS.items() for p in range(1, n + 1)]
fails = []
with cf.ThreadPoolExecutor(4) as ex:
    for (b, p), r in zip(jobs, ex.map(lambda a: get(*a), jobs)):
        if r.startswith('fail'): fails.append((b, p, r))
print('done', len(jobs), 'fails', len(fails), fails[:20])
