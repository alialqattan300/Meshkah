"""Split each hadith into sanad and matn, link narrators to راوي, and find the same hadith in the other books.
Writes /home/claude/meshkah/data/hadith/<book>/vNN.json and index.json."""
import json, re, collections, hashlib
from pathlib import Path

H = json.load(open(Path(__file__).parent / 'hadiths.json')) + json.load(open(Path(__file__).parent / 'hadiths2.json'))
RAWI = json.load(open('/home/claude/meshkah/data/rawi.json'))
OUT = Path('/home/claude/meshkah/data/hadith')
BOOKS = {
    'kafi': ('الكافي', 'الشيخ الكليني'),
    'faqih': ('من لا يحضره الفقيه', 'الشيخ الصدوق'),
    'tahdhib': ('تهذيب الأحكام', 'الشيخ الطوسي'),
    'istibsar': ('الاستبصار', 'الشيخ الطوسي'),
    'wasail': ('وسائل الشيعة', 'الحر العاملي'),
    'mustadrak': ('مستدرك الوسائل', 'الميرزا النوري'),
    'bihar': ('بحار الأنوار', 'العلامة المجلسي'),
}
# these three are kept as spans of the library pages (field a), not as a second copy of the text
PAGED = {'wasail': '/data/classics/wasail/v{v:03d}.json', 'mustadrak': '/data/classics/mustadrak/v{v:03d}.json', 'bihar': '/data/bihar/v{v:03d}.json'}
LIBID = {'bihar': 'bihar-v{v:03d}'}
# where a hadith is cited in the library, and the commentary on it
FIQH = {'jawahir': 'جواهر الكلام', 'madarik': 'مدارك الأحكام', 'masalik': 'مسالك الأفهام', 'rawda': 'الروضة البهية'}
SHARH = {'sharhkafi': 'شرح أصول الكافي للمازندراني'}

DIAC = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭـ]')


def norm(s):
    s = DIAC.sub('', s)
    s = re.sub('[إأآٱ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    s = re.sub(r'[^ء-ي\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


HONOR = re.compile(r'\(?\s*(?:عليهم|عليهما|عليه|عليها)\s+السلام\s*\)?|\(?\s*صلى الله عليه و\s*آله(?:\s+وسلم)?\s*\)?|\(?\s*صلوات الله عليه[م]?\s*\)?')
IMAM_EXACT = {'علي', 'جعفر', 'جده جعفر بن محمد', 'آبائه', 'ابائه', 'جده', 'علي بن أبي طالب', 'جعفر بن محمد عن أبيه'}
IMAMS = ['رسول الله', 'النبي', 'أمير المؤمنين', 'أبي عبد الله', 'أبا عبد الله', 'أبو عبد الله', 'أبي جعفر', 'أبا جعفر', 'أبو جعفر',
         'أبي الحسن', 'أبا الحسن', 'أبو الحسن', 'الرضا', 'الصادق', 'الباقر', 'جعفر بن محمد', 'محمد بن علي', 'موسى بن جعفر', 'علي بن الحسين',
         'أبي إبراهيم', 'أبا إبراهيم', 'العبد الصالح', 'أبي محمد', 'الحسين بن علي', 'الحسن بن علي', 'علي عليه', 'الماضي', 'أحدهما', 'الفقيه', 'صاحب الزمان', 'أبي القاسم']
NIMAMS = [norm(x) for x in IMAMS]
NEXACT = {norm(x) for x in IMAM_EXACT}


def split_sanad(t):
    """Return (index where the matn starts, narrator names in order). The sanad ends at the first Imam."""
    m = HONOR.search(t)
    if not m:
        m2 = re.search(r'قال\s*:', t)
        return (m2.end() if m2 and m2.start() < 400 else 0), []
    end = m.end()
    sanad = t[:m.start()]
    rest = t[end:]
    lead = re.match(r'\s*(?:أنه\s+)?(?:قال|قالا|يقول|كتب)?\s*:?\s*', rest)
    start = end + (lead.end() if lead else 0)
    if len(sanad) > 600:
        return start, []
    sanad = re.sub(r'^[^،:\n]{2,40}:\s*', lambda m: '' if 'عن' not in m.group(0) else m.group(0), sanad)  # «أمالي الصدوق:»
    s = re.sub(r'^(?:و?(?:ما\s+)?(?:أخبرني|أخبرنا|حدثني|حدثنا|روى|رواه|وروى|روي|عنه|وعنه|وبهذا الاسناد|وبهذا الإسناد|وبالإسناد|وبإسناده|وباسناده|بإسناده|باسناده))\b[^،]*?(?=عن\b)', '', sanad)
    parts = re.split(r'[،,]?\s*\bو?عن\b\s*|[،,]\s*', s)
    names = []
    for x in parts:
        x = re.sub(r'\s+(?:قال|قالا|قال\s*:.*|رفعه|يرفعه|مرسلا|مثله|جميعا|كلهم|رفعه إلى)\s*:?.*$', '', x).strip(' :،.')
        x = re.sub(r'^(?:و|ثم)\s+', '', x)
        x = re.sub(r'^و(?=(?:محمد|علي|أحمد|احمد|الحسين|الحسن|عبد|إبراهيم|ابراهيم|ابن|أبي|ابي|سعد|سهل|حماد|صفوان|يعقوب|موسى|جعفر|القاسم|العباس|فضالة|النضر))', '', x)  # «ومحمد بن إسماعيل»
        x = re.sub(r'\[|\]', '', x).strip()
        x = re.sub(r'\s+(?:بإسناده|باسناده|بإسناده عن|في .{2,40})$', '', x).strip()  # «محمد بن الحسن بإسناده»، «الصدوق في الخصال»
        if re.match(r'^(?:فقه الرضا|المفيد|الصدوق|الشيخ|ومنه|وفيه)$', x):
            continue
        if not x or len(x) > 60 or len(x.split()) > 8:
            continue
        x = x.lstrip('-– ').strip()
        if any(norm(x).startswith(n) for n in NIMAMS) or norm(x) in NEXACT:
            break
        if re.match(r'^و?(?:قال|قالا|يقول)\b', x):
            break
        x = re.sub(r'^(?:و?روى|و?رواه|و?حدثني|و?أخبرني|عنه|وعنه)\s+', '', x).strip()
        if not x or re.match(r'^(?:عنه|وعنه)$', x):
            continue
        if x == 'أبيه' and names and norm(names[-1]) == norm('علي بن إبراهيم'):
            x = 'إبراهيم بن هاشم'
        if re.match(r'^(?:سألت|سألته|سمعت|قلت|كتبت|كنت|دخلت|أنه|إن|ان|في|إذا|لا|من)\b', x):
            break
        names.append(x)
    return start, names[:14]


# ---- narrator lookup: a name in a sanad -> راوي id, only when the match is clear
by_name = collections.defaultdict(list)
COMMON1 = set(norm(x) for x in 'محمد علي أحمد احمد الحسن الحسين حسن حسين جعفر عبد إبراهيم ابراهيم موسى يحيى عيسى إسماعيل اسماعيل عمر عثمان سعد سعيد يونس هشام زيد زياد الفضل القاسم العباس حماد محمود يعقوب داود سليمان أبو ابو أبي ابي ابن بشر بكر خالد عمرو عبيد الفضائل'.split())
for r in RAWI['n']:
    # never link a sanad name to an Imam's own entry («علي بن محمد» in a sanad of الكافي is علان, not الإمام الهادي)
    if re.search(r'عليه السلام|عليهم السلام|عليهما السلام|\(عليه', r['name']) or len(r['name']) < 4:
        continue
    nn = norm(r['name'])
    by_name[nn].append((len(r['e']), r['id']))
    toks = nn.split()
    # a sanad cites «عمر بن حنظلة» for «عمر بن حنظلة العجلي البكري», «محمد بن مسلم» for «محمد بن مسلم بن رباح»
    keys = set()
    for k in range(2, len(toks)):
        if toks[k - 1] not in ('بن', 'ابو', 'ابي', 'ابن', 'عبد'):
            keys.add(' '.join(toks[:k]))
    if toks and toks[0] not in COMMON1 and len(toks) >= 3:
        keys.add(toks[0])  # «حريز»، «سماعة»، «صفوان»
    for k in keys:
        if k != nn:
            by_name[k].append((len(r['e']) / 2, r['id']))
for k in by_name:
    by_name[k].sort(reverse=True)
NAMES = {r['id']: norm(r['name']) for r in RAWI['n']}
ENTRIES = {r['id']: len(r['e']) for r in RAWI['n']}


def rawi_id(name):
    nn = norm(name)
    nn = re.sub(r'^(?:و|ابو|ابي|ابا)\s+(?=ابي|ابن)', '', nn)
    c = by_name.get(nn)
    if not c:
        return 0
    # «صفوان بن يحيى» is often listed twice: a bare entry and the full one («صفوان بن يحيى أبو محمد البجلي…»);
    # when a fuller name exists, a bare entry with few mentions is the same man, so drop it
    full = [x for x in c if len(NAMES[x[1]].split()) > len(nn.split())]
    if full:
        c = full
    if len(c) == 1:
        return c[0][1]
    # several people share the name: take the best known only when clearly ahead
    if c[0][0] >= 1.6 * max(0.5, c[1][0]) and c[0][0] >= 2:
        return c[0][1]
    return 0


# ---- matn fingerprints
STOP = set(norm(x) for x in 'قال قلت له في من عن على الى إلى ان أن لا ما هو هي ذلك هذا عليه السلام ابو ابي عبد الله و او ثم قد كان اذا إذا فقال'.split())


def toks(s):
    s = HONOR.sub(' ', s)
    return [w for w in norm(s).split() if w not in STOP and len(w) > 1]


def shingle_seq(ws, k=3):
    return [hashlib.md5(' '.join(ws[i:i + k]).encode()).digest()[:6] for i in range(max(0, len(ws) - k + 1))]


def run_in(seq, other):
    """longest stretch of consecutive 3-word phrases of seq that also occur in the set other"""
    best = cur = 0
    for g in seq:
        cur = cur + 1 if g in other else 0
        if cur > best:
            best = cur
    return best


def shingles(ws, k=3):
    return {hashlib.md5(' '.join(ws[i:i + k]).encode()).digest()[:6] for i in range(max(1, len(ws) - k + 1))} if len(ws) >= k else set()


# The common names of the Four Books' sanads, as the rijal scholars identify them. A name in a sanad is usually
# short («محمد بن يحيى») and several men share it, so the text alone can't pick one; these are the standard readings.
ALIAS = {
    'محمد بن يحيى': 13554, 'علي بن ابراهيم': 10456, 'ابراهيم بن هاشم': 280, 'الحسين بن سعيد': 3125, 'محمد بن الحسين': 12481,
    'الحسين بن محمد': 3247, 'علي بن محمد': 10906, 'سهل بن زياد': 8484, 'محمد بن مسلم': 13426, 'صفوان بن يحيي': 8805, 'صفوان': 8805,
    'حريز': 6422, 'حريز بن عبد الله': 6422, 'ابن ابي عمير': 12271, 'محمد بن ابي عمير': 12271, 'ابن محبوب': 2862, 'الحسن بن محبوب': 2862,
    'ابن مسكان': 9938, 'عبد الله بن مسكان': 9938, 'السكوني': 1803, 'النوفلي': 3295, 'يونس': 15217, 'يونس بن عبد الرحمن': 15217,
    'ابن فضال': 2839, 'الحسن بن علي بن فضال': 2839, 'زراره': 7548, 'زراره بن اعين': 7548, 'معاويه بن عمار': 13950, 'جميل': 6148,
    'جميل بن دراج': 6148, 'فضاله': 11706, 'فضاله بن ايوب': 11706, 'النضر': 4862, 'النضر بن سويد': 4862, 'عثمان بن عيسي': 10255,
    'احمد بن محمد بن عيسي': 1442, 'احمد بن محمد بن خالد': 1427, 'احمد بن ابي عبد الله': 1159, 'محمد بن عيسي': 13286,
    'عبد الله بن سنان': 9785, 'حماد بن عيسي': 6769, 'حماد بن عثمان': 6764, 'ابان': 24, 'ابان بن عثمان': 24, 'الفضل بن شاذان': 4199,
    'علي بن الحكم': 10582, 'معلي بن محمد': 13992, 'عبد الرحمن بن الحجاج': 9238, 'هشام بن سالم': 14649, 'اسحاق بن عمار': 1675,
    'علي بن رئاب': 10705, 'ابن رئاب': 10705, 'سماعه': 8427, 'سماعه بن مهران': 8427, 'محمد بن احمد بن يحيي': 12334, 'سعد بن عبد الله': 7954,
    'سعد': 7954, 'الوشاء': 2811, 'الحسن بن علي الوشاء': 2811, 'علي بن مهزيار': 10953, 'احمد بن محمد بن ابي نصر': 1412,
    'البزنطي': 1412, 'ابن ابي نصر': 1412, 'علي بن الحسن بن فضال': 10558, 'عبد الله بن المغيره': 9642, 'ابن المغيره': 9642,
    'عبد الله بن بكير': 9681, 'ابن بكير': 9681, 'الحسن بن علي بن يقطين': 2842, 'موسي بن القاسم': 14246, 'العباس بن معروف': 3957,
    'يعقوب بن يزيد': 15123, 'محمد بن اسماعيل بن بزيع': 12380, 'ابن بزيع': 12380,
    'ابن عيسي': 1442, 'سهل': 8484, 'ابي علي الاشعري': 1166, 'ابو علي الاشعري': 1166, 'احمد بن ادريس': 1166, 'علي بن جعفر': 10640,
    'جابر': 5795, 'جابر بن يزيد': 5795, 'ابي ايوب': 146, 'ابي ايوب الخزاز': 146, 'محمد بن يعقوب': 13595,
    'محمد بن الحسن الصفار': 12467, 'الصفار': 12467, 'محمد بن الحسن بن فروخ': 12467,
}
ALIAS = {norm(k): v for k, v in ALIAS.items()}
IDS = {r['id'] for r in RAWI['n']}


def alias(names, j):
    nn = norm(names[j])
    nxt = norm(names[j + 1]) if j + 1 < len(names) else ''
    prv = norm(names[j - 1]) if j else ''
    if nn == norm('أحمد بن محمد'):
        # after محمد بن يحيى, or in Tusi's chains, he is ابن عيسى; after «عدة من أصحابنا» it may be البرقي too, so leave that open
        return 1442 if prv in (norm('محمد بن يحيى'), norm('سعد بن عبد الله'), norm('محمد بن الحسن الصفار'), norm('الصفار')) else 0
    if nn == norm('محمد بن إسماعيل'):
        # Kulayni's «محمد بن إسماعيل عن الفضل بن شاذان» is النيسابوري; elsewhere he is usually ابن بزيع
        return 12374 if nxt.startswith(norm('الفضل بن شاذان')) else (12380 if prv and prv != norm('محمد بن يعقوب') else 0)
    if nn == norm('أبيه') and prv == norm('علي بن إبراهيم'):
        return 280
    v = ALIAS.get(nn, 0)
    return v if v in IDS else 0


for h in H:
    st, names = split_sanad(h['t'])
    h['s'] = st
    h['r'] = [[n, alias(names, j) or rawi_id(n)] for j, n in enumerate(names)]
    mt = h['t'][st:]
    if h['b'] in ('wasail', 'mustadrak', 'bihar'):
        # the compiler's notes after the hadith («ورواه الشيخ بإسناده … مثله»، «[بحار الأنوار: …]») are not its wording
        mt = re.split(r'\s(?:و?رواه|ورواها|ورواهما|ورواه الشيخ|ورواه الصدوق|ورواه الكليني|ورواه في|ورواه البرقي|وكذا الذي قبله|أقول:)\s', mt)[0]
        mt = re.sub(r'\[[^\]]{0,200}\]', ' ', mt)
    tw = toks(mt)
    h['seq'] = shingle_seq(tw)
    h['sh'] = set(h['seq'])
    h['ws'] = set(tw)

df = collections.Counter()
for h in H:
    df.update(h['sh'])
inv = collections.defaultdict(list)
for idx, h in enumerate(H):
    for g in h['sh']:
        if df[g] <= 80:
            inv[g].append(idx)

links = collections.defaultdict(dict)
for a, h in enumerate(H):
    cnt = collections.Counter()
    for g in h['sh']:
        if df[g] <= 80:
            for b in inv[g]:
                if b != a:
                    cnt[b] += 1
    A = len(h['sh'])
    for b, c in cnt.items():
        if c < 3 or b in links[a]:
            continue
        wa, wb = h['ws'], H[b]['ws']
        inter = len(wa & wb)
        ca, cb = inter / max(1, len(wa)), inter / max(1, len(wb))
        # words alone can match two different hadiths on one topic, so «same» and «part» also need shared phrases
        sa, sb = h['sh'], H[b]['sh']
        si = len(sa & sb)
        pa, pb = si / max(1, len(sa)), si / max(1, len(sb))
        if min(ca, cb) >= 0.72 and min(pa, pb) >= 0.35:
            rel = 'same'
        elif max(ca, cb) >= 0.8 and max(pa, pb) >= 0.55:
            rel = 'part'
        else:
            # «بمعناه» was the noisiest kind: two hadiths on one topic share words but not phrases.
            # Keep it only when most words are shared and a real stretch of the wording carries over.
            short, other = (h, H[b]) if len(h['seq']) <= len(H[b]['seq']) else (H[b], h)
            r = run_in(short['seq'], other['sh'])
            if max(ca, cb) >= 0.6 and r >= 2 and r >= 0.12 * max(1, len(short['seq'])):
                rel = 'meaning'
            else:
                continue
        links[a][b] = rel
        links[b][a] = rel

stats = collections.Counter(r for d in links.values() for r in d.values())
print('links', {k: v // 2 for k, v in stats.items()}, 'with any', sum(1 for d in links.values() if d))
print('narrators linked', sum(1 for h in H for n in h['r'] if n[1]), 'of', sum(len(h['r']) for h in H))

ORDER = {'same': 0, 'part': 1, 'meaning': 2}
# ---- citations in the fiqh books and the commentary: pages that carry enough of the hadith's distinctive shingles
CL = Path('/home/claude/meshkah/data/classics')
want = {g for h in H for g in h['sh'] if df[g] <= 200}
page_hits = collections.defaultdict(list)  # shingle -> [page ids]
pages = []
for b in list(FIQH) + list(SHARH):
    for f in sorted(CL.joinpath(b).glob('v*.json')):
        d = json.load(open(f))
        for u, t in enumerate(d['pages']):
            sh = shingles(toks(t))
            pid = len(pages)
            pages.append((b, d['vol'], u, d['pno'][u]))
            for g in sh & want:
                page_hits[g].append(pid)
print('library pages', len(pages), 'shingles indexed', len(page_hits))
for h in H:
    seqd = h['seq']
    dist = {g for g in seqd if df[g] <= 80}
    h['l'], h['c'] = [], []
    if len(seqd) < 3:
        continue
    # for each page: which positions of the hadith's wording it carries
    posmap = collections.defaultdict(set)
    for k, g in enumerate(seqd):
        hits = page_hits.get(g)
        if hits and len(hits) <= 300:
            for pid in hits:
                posmap[pid].add(k)
    lib, com = [], []
    for pid, ks in posmap.items():
        if len(ks) < 3:
            continue
        run = cur = 0
        for k in range(len(seqd)):
            cur = cur + 1 if k in ks else 0
            run = max(run, cur)
        cover = len(ks) / len(seqd)
        b, v, u, p = pages[pid]
        # a citation is either most of the hadith, or an unbroken quotation of about eight words or more;
        # a short hadith has to be there nearly whole
        if len(seqd) <= 6:
            ok = run >= len(seqd) - 1
        else:
            ok = (cover >= 0.5 and run >= 3) or run >= 6
        if not ok:
            continue
        if b in SHARH:
            if h['b'] == 'kafi' and (cover >= 0.55 or run >= 10):
                com.append([b, v, u, p, run + cover])
        else:
            lib.append([b, v, u, p, run + cover])
    lib.sort(key=lambda x: -x[4])
    h['l'] = sorted(lib[:30], key=lambda x: (list(FIQH).index(x[0]), x[1], x[2]))
    h['c'] = sorted(com, key=lambda x: -x[4])[:3]
print('hadiths cited in fiqh books', sum(1 for h in H if h['l']), 'with commentary', sum(1 for h in H if h['c']))

# where the hadith's page sits in the library copy of the same volume (data/classics), so «افتح في الكتاب» can jump there
PNO = {}
for b in ('kafi', 'faqih', 'tahdhib', 'istibsar'):
    for f in Path('/home/claude/meshkah/data/classics', b).glob('v*.json'):
        d = json.load(open(f))
        PNO[(b, d['vol'])] = {p: k for k, p in enumerate(d['pno'])}

vols = collections.defaultdict(list)
for a, h in enumerate(H):
    xs = sorted(links[a].items(), key=lambda kv: (ORDER[kv[1]], list(BOOKS).index(H[kv[0]]['b']), H[kv[0]]['v'], H[kv[0]]['i']))[:40]
    e = {'i': h['i'], 'n': h['n'], 'p': h['p'], 'k': h['k'], 'bab': h['bab'], 's': h['s'], 'r': h['r'],
         'x': [[H[b]['id'], rel, H[b]['p'], H[b]['n']] for b, rel in xs]}
    if h['b'] in PAGED:
        e['u'], e['a'] = h['u'], h['a']  # text = the library pages a[0]..a[2], cut at a[1] and a[3]
    else:
        e['u'], e['t'] = PNO.get((h['b'], h['v']), {}).get(h['p'], -1), h['t']
    if h['l']:
        e['l'] = [x[:4] for x in h['l']]
    if h['c']:
        e['c'] = [x[:4] for x in h['c']]
    vols[(h['b'], h['v'])].append(e)
if OUT.exists():
    for f in OUT.rglob('*.json'):
        f.unlink()
idx = {'v': 2, 'source': 'OpenITI (github.com/OpenITI)', 'books': {}, 'lib': FIQH, 'sharh': SHARH}
for (b, v), hs in vols.items():
    d = OUT / b
    d.mkdir(parents=True, exist_ok=True)
    json.dump({'book': b, 'vol': v, 'h': hs}, open(d / f'v{v:02d}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
for b, (name, by) in BOOKS.items():
    vs = sorted(v for (bb, v) in vols if bb == b)
    idx['books'][b] = {'name': name, 'by': by, 'vols': {str(v): len(vols[(b, v)]) for v in vs}}
    if b in PAGED:
        idx['books'][b]['pages'] = PAGED[b]
    idx['books'][b]['libid'] = LIBID.get(b, 'cls-' + b + '-v{v:03d}')
json.dump(idx, open(OUT / 'index.json', 'w'), ensure_ascii=False)
