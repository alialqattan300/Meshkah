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
    if (re.search(r'عليه السلام|عليهم السلام|عليهما السلام|\(عليه', r['name']) and not r['name'].startswith('علي بن جعفر بن محمد')) or len(r['name']) < 4:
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
    'محمد بن يحيى': 'محمد بن يحيى أبو جعفر العطار القمي', 'علي بن ابراهيم': 'علي بن إبراهيم بن هاشم أبو الحسن القمي', 'ابراهيم بن هاشم': 'إبراهيم بن هاشم أبو إسحاق القمي أصله كوفي', 'الحسين بن سعيد': 'الحسين بن سعيد بن حماد بن مهران الأهوازي', 'محمد بن الحسين': 'محمد بن الحسين بن أبي الخطاب الزيات الكوفي',
    'الحسين بن محمد': 'الحسين بن محمد بن عامر', 'علي بن محمد': 'علي بن محمد بن إبراهيم بن ابان الرازي الكليني', 'سهل بن زياد': 'سهل بن زياد الادمي الرازي', 'محمد بن مسلم': 'محمد بن مسلم بن رباح أبو جعفر الأوقص الطحان', 'صفوان بن يحيي': 'صفوان بن يحيى أبو محمد البجلي بياع السابري', 'صفوان': 'صفوان بن يحيى أبو محمد البجلي بياع السابري',
    'حريز': 'حريز بن عبد الله السجستاني أبو محمد الأزدي', 'حريز بن عبد الله': 'حريز بن عبد الله السجستاني أبو محمد الأزدي', 'ابن ابي عمير': 'محمد بن أبي عمير زياد', 'محمد بن ابي عمير': 'محمد بن أبي عمير زياد', 'ابن محبوب': 'الحسن بن محبوب السراد', 'الحسن بن محبوب': 'الحسن بن محبوب السراد',
    'ابن مسكان': 'عبد الله بن مسكان أبو محمد', 'عبد الله بن مسكان': 'عبد الله بن مسكان أبو محمد', 'السكوني': 'إسماعيل بن أبي زياد يعرف', 'النوفلي': 'الحسين بن يزيد النوفلي', 'يونس': 'يونس بن عبد الرحمان', 'يونس بن عبد الرحمن': 'يونس بن عبد الرحمان',
    'ابن فضال': 'الحسن بن علي بن فضال كوفي', 'الحسن بن علي بن فضال': 'الحسن بن علي بن فضال كوفي', 'زراره': 'زرارة بن أعين بن سنس الشيباني', 'زراره بن اعين': 'زرارة بن أعين بن سنس الشيباني', 'معاويه بن عمار': 'معاوية بن عمار بن أبي معاوية البجلي الدهني', 'جميل': 'جميل بن دراج ودراج',
    'جميل بن دراج': 'جميل بن دراج ودراج', 'فضاله': 'فضالة بن أيوب الأزدي عربي صميم', 'فضاله بن ايوب': 'فضالة بن أيوب الأزدي عربي صميم', 'النضر': 'النضر بن سويد الصيرفي', 'النضر بن سويد': 'النضر بن سويد الصيرفي', 'عثمان بن عيسي': 'عثمان بن عيسى العامري',
    'احمد بن محمد بن عيسي': 'أحمد بن محمد بن عيسى الأشعري القمي', 'احمد بن محمد بن خالد': 'أحمد بن محمد بن خالد', 'احمد بن ابي عبد الله': 'أحمد بن أبي عبد الله البرقي', 'محمد بن عيسي': 'محمد بن عيسى بن عبيد بن يقطين بن موسى',
    'عبد الله بن سنان': 'عبد الله بن سنان ابن طريف', 'حماد بن عيسي': 'حماد بن عيسى أبو محمد الجهني مولى', 'حماد بن عثمان': 'حماد بن عثمان بن عمرو بن خالد الفزاري مولاهم', 'ابان': 'أبان بن عثمان الأحمر البجلي مولاهم', 'ابان بن عثمان': 'أبان بن عثمان الأحمر البجلي مولاهم', 'الفضل بن شاذان': 'الفضل بن شاذان ابن الخليل أبو محمد الأزدي النيسابوري',
    'علي بن الحكم': 'علي بن الحكم بن الزبير', 'معلي بن محمد': 'معلى بن محمد البصري أبو الحسن', 'عبد الرحمن بن الحجاج': 'عبد الرحمن بن الحجاج البجلي مولاهم', 'هشام بن سالم': 'هشام بن سالم الجواليقي الجعفي', 'اسحاق بن عمار': 'إسحاق بن عمار الكوفي الصيرفي',
    'علي بن رئاب': 'علي بن رئاب الكوفي', 'ابن رئاب': 'علي بن رئاب الكوفي', 'سماعه': 'سماعة بن مهران بن عبد الرحمان الحضرمي', 'سماعه بن مهران': 'سماعة بن مهران بن عبد الرحمان الحضرمي', 'محمد بن احمد بن يحيي': 'محمد بن أحمد بن يحيى بن عمران الأشعري القمي', 'سعد بن عبد الله': 'سعد بن عبد الله بن أبي خلف الأشعري القمي',
    'سعد': 'سعد بن عبد الله بن أبي خلف الأشعري القمي', 'الوشاء': 'الحسن بن علي الوشاء الكوفي', 'الحسن بن علي الوشاء': 'الحسن بن علي الوشاء الكوفي', 'علي بن مهزيار': 'علي بن مهزيار الأهوازي أبو الحسن دورقي الأصل', 'احمد بن محمد بن ابي نصر': 'أحمد بن محمد بن أبي نصر البزنطي',
    'البزنطي': 'أحمد بن محمد بن أبي نصر البزنطي', 'ابن ابي نصر': 'أحمد بن محمد بن أبي نصر البزنطي', 'علي بن الحسن بن فضال': 'علي بن الحسن بن فضال', 'عبد الله بن المغيره': 'عبد الله بن المغيرة أبو محمد البجلي', 'ابن المغيره': 'عبد الله بن المغيرة أبو محمد البجلي',
    'عبد الله بن بكير': 'عبد الله بن بكير بن أعين الشيباني', 'ابن بكير': 'عبد الله بن بكير بن أعين الشيباني', 'الحسن بن علي بن يقطين': 'الحسن بن علي بن يقطين بن موسى', 'موسي بن القاسم': 'موسى بن القاسم بن معاوية بن وهب البجلي', 'العباس بن معروف': 'العباس بن معروف أبو الفضل',
    'يعقوب بن يزيد': 'يعقوب بن يزيد بن حماد الأنباري السلمي', 'محمد بن اسماعيل بن بزيع': 'محمد بن إسماعيل بن بزيع أبو جعفر', 'ابن بزيع': 'محمد بن إسماعيل بن بزيع أبو جعفر',
    'ابن عيسي': 'أحمد بن محمد بن عيسى الأشعري القمي', 'سهل': 'سهل بن زياد الادمي الرازي', 'ابي علي الاشعري': 'أحمد بن إدريس أبو علي', 'ابو علي الاشعري': 'أحمد بن إدريس أبو علي', 'احمد بن ادريس': 'أحمد بن إدريس أبو علي', 'علي بن جعفر': 'علي بن جعفر بن محمد',
    'جابر': 'جابر بن يزيد بن الحارث بن عبد يغوث الجعفي', 'جابر بن يزيد': 'جابر بن يزيد بن الحارث بن عبد يغوث الجعفي', 'ابي ايوب': 'إبراهيم بن زياد أبو أيوب الخزاز الكوفي', 'ابي ايوب الخزاز': 'إبراهيم بن زياد أبو أيوب الخزاز الكوفي', 'محمد بن يعقوب': 'محمد بن يعقوب بن إسحاق أبو جعفر الكليني',
    'محمد بن الحسن الصفار': 'محمد بن الحسن بن فروخ الصفار', 'الصفار': 'محمد بن الحسن بن فروخ الصفار', 'محمد بن الحسن بن فروخ': 'محمد بن الحسن بن فروخ الصفار',
}
BYNAME = {}
for r in sorted(RAWI['n'], key=lambda r: -len(r['e'])):
    BYNAME.setdefault(norm(r['name']), r['id'])


def rid(name):
    """the راوي id of a narrator given by his full name, or the best-known entry whose name starts with it"""
    nn = norm(name)
    if nn in BYNAME:
        return BYNAME[nn]
    c = [r for r in RAWI['n'] if norm(r['name']).startswith(nn + ' ')]
    return max(c, key=lambda r: len(r['e']))['id'] if c else 0


ALIAS = {norm(k): rid(v) for k, v in ALIAS.items()}
IDS = {r['id'] for r in RAWI['n']}
SPECIAL = {k: rid(v) for k, v in {'ibn_isa': 'أحمد بن محمد بن عيسى الأشعري القمي', 'naysaburi': 'محمد بن إسماعيل النيسابوري',
                                   'bazi': 'محمد بن إسماعيل بن بزيع أبو جعفر', 'ibrahim': 'إبراهيم بن هاشم أبو إسحاق القمي',
                                   'hashimi': 'علي بن حسان بن كثير الهاشمي', 'wasiti': 'علي بن حسان الواسطي أبو الحسين القصير'}.items()}


def alias(names, j):
    nn = norm(names[j])
    nxt = norm(names[j + 1]) if j + 1 < len(names) else ''
    prv = norm(names[j - 1]) if j else ''
    if nn == norm('أحمد بن محمد'):
        # after محمد بن يحيى, or in Tusi's chains, he is ابن عيسى; after «عدة من أصحابنا» it may be البرقي too, so leave that open
        return SPECIAL['ibn_isa'] if prv in (norm('محمد بن يحيى'), norm('سعد بن عبد الله'), norm('محمد بن الحسن الصفار'), norm('الصفار')) else 0
    if nn == norm('محمد بن إسماعيل'):
        # Kulayni's «محمد بن إسماعيل عن الفضل بن شاذان» is النيسابوري; elsewhere he is usually ابن بزيع
        return SPECIAL['naysaburi'] if nxt.startswith(norm('الفضل بن شاذان')) else (SPECIAL['bazi'] if prv and prv != norm('محمد بن يعقوب') else 0)
    if nn == norm('أبيه') and prv == norm('علي بن إبراهيم'):
        return SPECIAL['ibrahim']
    if nn == norm('علي بن حسان'):
        # the one who narrates from his uncle عبد الرحمن بن كثير is الهاشمي (ضعيف); the others are الواسطي (ثقة)
        return SPECIAL['hashimi'] if re.match(r'(?:عمه )?عبد الرحما?ن (?:بن|ابن) كثير|عمه', nxt) else SPECIAL['wasiti']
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
