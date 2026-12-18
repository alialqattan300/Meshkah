"""Group rijal entries into narrators, extract the scholars' rulings and the
narrators' teachers and students, and write rawi.json for Meshkah.

Everything here is automatic: the page shows the source text beside every
extracted ruling so the reader can check it.
"""
import json, re
from collections import defaultdict
from pathlib import Path

LONG_CAP = {'jami': 1500, 'wahid': 1500, 'iklil': 1500, 'damad': 1500, 'darajat': 2500, 'takmila': 2500, 'tatmim': 2500, 'amal': 2500, 'tahrir': 2500}
NO_VERDICT = {'kashshi', 'wahid', 'iklil', 'damad', 'tahrir', 'darajat', 'takmila', 'tatmim', 'jami'}
NEW_BOOKS = {'naqd', 'taraif', 'jami', 'idah', 'maalim', 'muntajab', 'tahrir', 'damad', 'amal', 'tatmim', 'takmila', 'darajat', 'iklil', 'wahid'}
HONOR = re.compile(r'^(?:(?:\[|الفقيه|الثقة|الشيخ|شيخنا|السيد|سيدنا|الأمير|الامير|الزاهد|المولى|مولانا|المير|ميرزا|الميرزا|مير|آقا|الحاج|العالم|الفاضل|العلامة|الامام|الإمام|الأديب|الاديب|القاضي|الواعظ|الشريف|النقيب|المحدث|الجليل|الأجل|الاجل|الحكيم|المحقق|الخطيب|الصدر|ابو|أبو)\s+|\S+\s*-?\s*الدين\s+)+')
NAME_CUT = re.compile(r'(?:\s(?:عن|عنه|يروي|روى|روت|رويا|في|له|وله|يجئ|مر|ثقة|ضعيف|كوفي|قمي|من|وفي|الذي|قوله|كان|عالم|فاضل|فقيه|بلغني|انتهى|سيجئ|عد|رحمه|قدس|شاعر|صالح|ذكره|المتوفى|نزيل)\s|["\.:؛])')

HERE = Path(__file__).parent
entries = json.loads((HERE / 'entries.json').read_text(encoding='utf-8'))

BOOK_INFO = {
    'najashi': ('رجال النجاشي', 'النجاشي', 450),
    'tusi_fihrist': ('الفهرست للطوسي', 'الطوسي في الفهرست', 460),
    'tusi_rijal': ('رجال الطوسي', 'الطوسي في الرجال', 460),
    'kashshi': ('اختيار معرفة الرجال (رجال الكشي)', 'الكشي', 460),
    'ghadairi': ('رجال ابن الغضائري', 'ابن الغضائري', 450),
    'khulasa': ('خلاصة الأقوال للعلامة الحلي', 'العلامة الحلي', 726),
    'ibndawud': ('رجال ابن داود الحلي', 'ابن داود', 740),
    'idah': ('إيضاح الاشتباه للعلامة الحلي', 'العلامة في الإيضاح', 726),
    'maalim': ('معالم العلماء لابن شهرآشوب', 'ابن شهرآشوب', 588),
    'naqd': ('نقد الرجال للتفرشي', 'التفرشي', 1044),
    'jami': ('جامع الرواة للأردبيلي', 'الأردبيلي', 1101),
    'taraif': ('طرائف المقال للبروجردي', 'البروجردي', 1313),
    'muntajab': ('فهرست منتجب الدين', 'منتجب الدين', 585),
    'tahrir': ('التحرير الطاووسي', 'صاحب المعالم', 1011),
    'damad': ('تعليقة الداماد على رجال الكشي', 'الداماد', 1041),
    'amal': ('أمل الآمل للحر العاملي', 'الحر العاملي', 1104),
    'darajat': ('الدرجات الرفيعة في طبقات الشيعة', 'السيد علي خان', 1120),
    'iklil': ('إكليل المنهج للكرباسي', 'الكرباسي', 1175),
    'tatmim': ('تتميم أمل الآمل', 'القزويني', 1200),
    'wahid': ('تعليقة الوحيد على منهج المقال', 'الوحيد البهبهاني', 1205),
    'takmila': ('تكملة أمل الآمل', 'السيد حسن الصدر', 1354),
    'khoei': ('معجم رجال الحديث للسيد الخوئي', 'السيد الخوئي', 1413),
}

# ---------- text helpers ----------
DIAC = re.compile(r'[ؐ-ًؚ-ٰٟۖ-ۭـ]')


def norm(s):
    s = s.replace('ﷲ', 'الله').replace('ﷺ', ' ')
    s = DIAC.sub('', s)
    s = re.sub(r'[أإآٱ]', 'ا', s)
    s = s.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    s = s.replace('الرحمان', 'الرحمن')
    s = re.sub(r'\((?:عليه|عليها|عليهما|عليهم)[^)]*\)', ' ', s)
    s = re.sub(r'(?:عليه|عليهما|عليهم) السلام', ' ', s)
    s = re.sub(r'[^ء-ي\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


COMPOUND = {'عبد', 'ابي', 'ابو', 'ام', 'ذي', 'ذو', 'ابا'}
SONOF = {'بن', 'ابن', 'بنت'}


def take(tok, i):
    if i >= len(tok):
        return None, i
    w = tok[i]
    if w in COMPOUND and i + 1 < len(tok):
        if w != 'عبد' and tok[i + 1] == 'عبد' and i + 2 < len(tok):
            return w + ' عبد ' + tok[i + 2], i + 3
        return w + ' ' + tok[i + 1], i + 2
    return w, i + 1


def chain(name_norm):
    tok = name_norm.split()
    first, i = take(tok, 0)
    if not first:
        return [], []
    ch = [first]
    while i < len(tok) and tok[i] in SONOF:
        nxt, i = take(tok, i + 1)
        if not nxt:
            break
        ch.append(nxt)
    return ch, tok[i:]


# ---------- 1. tidy entries and give each a name ----------
fixed = []
for e in entries:
    t = re.sub(r'^[\s\-–]+', '', e['text']).strip()
    if e['book'] != 'kashshi' and e['n'] is None and fixed and t.startswith('و') and fixed[-1]['book'] == e['book']:
        fixed[-1]['text'] += ' ' + t
        continue
    t = t.replace('سلا م', 'سلام')
    e['text'] = t
    e['_namesrc'] = re.sub(r'\s-\s*ب[^-]{0,160}?-\s*', ' ', (e['name'] or '') + ' ' + t[:200]) if e['book'] != 'ibndawud' else ''
    if e['book'] == 'ibndawud':
        e['name'] = re.sub(r'^[\s$\d\-]+', '', e['name']).strip()
    if not e['name']:
        src = re.sub(r'\s-\s*ب[^-]{0,160}?-\s*', ' ', t)
        src = re.sub(r'^(\S+) ابن ', r'\1 بن ', src)
        head = re.split(r'[،,.:؛]| - |\s(?:روى|له كتاب|له كتب|ثقة|يكنى|من أصحاب|مولى)\s', src, maxsplit=1)[0]
        e['name'] = head.strip()[:80]
    e['name'] = re.sub(r'\s+', ' ', e['name']).strip(' -،,')
    if e['book'] in NEW_BOOKS:
        e['name'] = NAME_CUT.split(' ' + e['name'] + ' ', maxsplit=1)[0].strip(' -،,[]')
        e['name'] = re.sub(r'\s*\(\d+\)?\s*', ' ', e['name']).strip()
        stripped = HONOR.sub('', e['name'] + ' ').strip()
        if len(stripped.split()) >= 2:
            e['name'] = stripped
        e['name'] = re.sub(r'[\s\d()٠-٩]+$', '', e['name']).strip()
    if not e['name'] or len(e['text']) < 2 and e['book'] != 'ibndawud':
        continue
    fixed.append(e)
entries = fixed

# ---------- 2. cluster entries into narrators ----------
def nisbas(rest):
    return [w for w in rest[:6] if w.startswith('ال') and len(w) > 3 and w not in ('الله', 'السلام')]


def first_nisba(rest):
    ns = nisbas(rest)
    return ns[0] if ns else ''


for e in entries:
    if e['book'] == 'ibndawud':
        tail = e['text'][:120]
        tail = re.sub(r'^(?:\s*[،,]?\s*ب[^،,]*[،,])+', ' ', tail)
        nn = norm(e['name'] + ' ' + tail)
    else:
        nn = norm(e['name'])
    ch, rest = chain(nn)
    e['_chain'] = ch
    e['_nisba'] = first_nisba(rest)
    e['_nisbas'] = nisbas(rest)
    if len(ch) >= 3:
        e['_key'] = ' بن '.join(ch[:3])
    elif len(ch) == 2:
        e['_key'] = ' بن '.join(ch) + ('|' + e['_nisba'] if e['_nisba'] else '')
    else:
        e['_key'] = ' '.join(nn.split()[:3])

groups = defaultdict(list)
for e in entries:
    groups[e['_key']].append(e)

# merge two-name groups into the three-name group of the same person.
# A two-name group joins a longer group when its nisba (or, with no nisba,
# nothing else) points to exactly one candidate.
def group_text(k):
    return ' '.join(norm(x['name'] + ' ' + x['text'][:400]) for x in groups[k])


from difflib import SequenceMatcher

# 1) three-name groups that differ only by a misspelt third name (سنس / سنسن)
by_two = defaultdict(list)
for k in list(groups):
    parts = k.split(' بن ')
    if len(parts) >= 3 and '|' not in k:
        by_two[' بن '.join(parts[:2])].append(k)
for base, ks in by_two.items():
    ks.sort(key=lambda k: -len(groups[k]))
    for i, a in enumerate(ks):
        if a not in groups:
            continue
        for b in ks[i + 1:]:
            if b in groups and SequenceMatcher(None, a.split(' بن ')[2], b.split(' بن ')[2]).ratio() >= 0.75:
                groups[a].extend(groups.pop(b))

texts = {k: group_text(k) for k in groups}
nis_freq = defaultdict(int)
for k in groups:
    for n in {n for x in groups[k] for n in x['_nisbas']}:
        nis_freq[n] += 1
COMMON = {n for n, c in nis_freq.items() if c > 120}
print('common nisbas', sorted(COMMON, key=lambda n: -nis_freq[n])[:30])


def distinct_nisbas(k):
    return {n for x in groups[k] for n in x['_nisbas'] if n not in COMMON}


by_prefix = defaultdict(set)
two = defaultdict(list)
for k in groups:
    base = k.split('|')[0]
    parts = base.split(' بن ')
    if len(parts) >= 3:
        by_prefix[' بن '.join(parts[:2])].add(k)
    elif len(parts) == 2:
        two[base].append(k)

for base, keys in two.items():
    longs = by_prefix.get(base, set())
    nisba_keys = [k for k in keys if '|' in k]
    plain = [k for k in keys if '|' not in k]
    # 2) a two-name group with a distinctive nisba joins the one longer group that has it
    for k in nisba_keys:
        ns = distinct_nisbas(k)
        live = [t for t in longs if t in groups]
        if not ns and len(live) == 1:
            ns = {n for x in groups[k] for n in x['_nisbas']}
        hits = [t for t in live if any(n in texts[t] for n in ns)]
        if len(hits) == 1:
            groups[hits[0]].extend(groups.pop(k))
            texts[hits[0]] += ' ' + ' '.join(ns)
    # 3) two-name groups sharing a distinctive nisba belong together
    left = [k for k in nisba_keys if k in groups]
    for i, a in enumerate(left):
        if a not in groups:
            continue
        for b in left[i + 1:]:
            if b in groups and distinct_nisbas(a) & distinct_nisbas(b):
                groups[a].extend(groups.pop(b))
    # 4) a bare two-name group joins the only candidate there is
    for k in plain:
        if k not in groups:
            continue
        cands = [t for t in longs if t in groups] + [t for t in nisba_keys if t in groups]
        if len([t for t in longs if t in groups]) == 1:
            groups[[t for t in longs if t in groups][0]].extend(groups.pop(k))
        elif len(cands) == 1:
            groups[cands[0]].extend(groups.pop(k))

# ---------- 3. rulings ----------
TERMS = [
    # (regex on normalized text, label, kind)
    (r'ليس بثقه|غير ثقه|لم يوثق|ليس بذاك|ليس بالثبت', 'غير ثقة', 'jarh'),
    (r'ثقه ثقه', 'ثقة ثقة', 'tawthiq'),
    (r'ثقه', 'ثقة', 'tawthiq'),
    (r'صحيح الحديث', 'صحيح الحديث', 'tawthiq'),
    (r'صدوقا?', 'صدوق', 'tawthiq'),
    (r'جليل القدر|عظيم المنزله|عظيم القدر', 'جليل القدر', 'tawthiq'),
    (r'وجه (?:اصحابنا|من وجوه|في اصحابنا|الطايفه)|من وجوه اصحابنا', 'وجه من وجوه الأصحاب', 'tawthiq'),
    (r'اجمعت العصابه', 'من أصحاب الإجماع', 'tawthiq'),
    (r'لا باس به', 'لا بأس به', 'madh'),
    (r'ممدوحا?', 'ممدوح', 'madh'),
    (r'مسكون الي روايته', 'مسكون إلى روايته', 'madh'),
    (r'خير فاضل|كان خيرا|فاضلا', 'فاضل خيّر', 'madh'),
    (r'ضعيفا? جدا', 'ضعيف جداً', 'jarh'),
    (r'ضعيفا?|ضعفه|ضعفوه', 'ضعيف', 'jarh'),
    (r'كذابا?', 'كذّاب', 'jarh'),
    (r'وضاعا?|يضع الحديث', 'وضّاع', 'jarh'),
    (r'متهما?', 'متّهم', 'jarh'),
    (r'غال|غاليا|من الغلاه|في مذهبه غلو|غلا', 'غالٍ', 'jarh'),
    (r'مرتفع القول', 'مرتفع القول', 'jarh'),
    (r'فاسد المذهب', 'فاسد المذهب', 'madhhab'),
    (r'فاسد الروايه', 'فاسد الرواية', 'jarh'),
    (r'مخلطا?|مختلطا?|تخليط', 'مخلّط', 'jarh'),
    (r'مضطرب الحديث|مضطرب', 'مضطرب الحديث', 'jarh'),
    (r'ليس بشيء', 'ليس بشيء', 'jarh'),
    (r'لا يلتفت اليه', 'لا يُلتفت إليه', 'jarh'),
    (r'يعرف حديثه وينكر|يعرف وينكر', 'يُعرف حديثه ويُنكر', 'jarh'),
    (r'ملعون', 'ملعون', 'jarh'),
    (r'واقفي|واقفيا|من الواقفه|وقف علي (?:ابي الحسن|موسي|الكاظم)', 'واقفي', 'madhhab'),
    (r'فطحي|فطحيا|من الفطحيه', 'فطحي', 'madhhab'),
    (r'زيدي|زيديا', 'زيدي', 'madhhab'),
    (r'عامي|عاميا|من العامه', 'عامّي', 'madhhab'),
    (r'بتري|بتريا', 'بتري', 'madhhab'),
    (r'ناووسي', 'ناووسي', 'madhhab'),
    (r'كيساني', 'كيساني', 'madhhab'),
    (r'مجهولا?', 'مجهول', 'majhul'),
    (r'مهمل', 'مهمل', 'majhul'),
    (r'اسند عنه', 'أسند عنه', 'other'),
]
TERM_RX = [(re.compile(r'(?<![ء-ي])(?:' + rx + r')(?![ء-ي])'), lab, kind) for rx, lab, kind in TERMS]
# abbreviations Ibn Dawud uses for his sources
IBND = {'جش': 'النجاشي', 'جخ': 'رجال الطوسي', 'ست': 'الفهرست', 'كش': 'الكشي', 'غض': 'ابن الغضائري', 'قي': 'البرقي', 'عق': 'العقيقي', 'قد': 'ابن عقدة'}


def norm_map(s):
    """Normalized text plus, for each of its characters, the index in s it came from."""
    out, idx = [], []
    for i, ch in enumerate(s):
        n = norm(ch) if ch.strip() else ' '
        if ch == 'ﷲ':
            n = 'الله'
        for c in n or '':
            out.append(c); idx.append(i)
    return ''.join(out), idx


# Only the part of an entry that speaks about its own man counts. An entry goes on to the chains to his books
# («أخبرنا…»), to stories (الكشي), or to other men («ولنا محمد بن قيس…، ضعيف»); a ruling there is about someone else.
HEAD_END = re.compile(r'(?<![ء-ي])(?:اخبرنا|اخبرني|حدثنا|حدثني|انبانا|(?<!ما )رواه|روي عنه|ولنا|واما|وهناك|وفي طبقته|وغيره|روي الكشي|قال الكشي|روي ابن|وقال ابن|اقول)(?![ء-ي])')
HEAD_LEN = {'najashi': 600, 'tusi_fihrist': 450, 'tusi_rijal': 300, 'ghadairi': 500, 'khulasa': 700, 'ibndawud': 500, 'naqd': 500,
            'taraif': 350, 'idah': 400, 'maalim': 300, 'muntajab': 400, 'amal': 500, 'tatmim': 500, 'takmila': 600, 'darajat': 600}
# rijal statements inside الكشي's narrations: «قال أبو عمرو…», «قال نصر بن الصباح…», «قال محمد بن مسعود…»
KASHSHI_SAY = re.compile(r'قال (?:ابو عمرو|الكشي|نصر بن الصباح|نصر|محمد بن مسعود|ابو النضر|العياشي|حمدويه|علي بن الحسن|ابن فضال|ابو جعفر الكشي)')
# a «ضعيف» that is about a chain, a hadith or what he narrates, not the man
NOT_MAN = re.compile(r'(?<![ء-ي])(?:طريق|بطريق|سند|بسند|السند|الطريق|الخبر|خبر|طريقه|طريقه الي)\s+(?:\S+\s+)?$')
NOT_MAN_AFTER = re.compile(r'^\s*(?:السند|الطريق|الاسناد)')
# a man «ضعّفه القميون، وهو ثقة»: the weakening is reported, and answered
REPORTED = re.compile(r'(?:ضعفه|ضعفوه|يضعفه|ويضعفه|طعن عليه|غمز عليه|غمزه)\s+(?:القميون|اصحابنا|بعض|جماعه|قوم|ابن الوليد|ابن الغضايري|الصدوق|القميين)|ضعفوه\s+وهو\s+(?:عندي\s+)?ثقه')
# a ruling about his father, brother or son: «ضعيف. وأبوه ثقة»
KIN_PRE = re.compile(r'(?<![ء-ي])(?<!عن )(?:ابوه|وابوه|اخوه|واخوه|ابنه|وابنه|ولده|وولده|جده|وجده|عمه|وعمه|اخيه|ابيه)\s+(?:\S+\s+)?$')
# what others said, quoted: «وقد قيل فيه تخليط»
SAID_PRE = re.compile(r'(?<![ء-ي])(?:قيل فيه|قيل انه|وقيل|قيل|يقال(?! له)|ويقال(?! له)|يضعفه|ويضعفه|ضعفه قوم|قال بعض|زعم|زعموا)\s+(?:\S+\s+){0,2}$')
# «وما ورد فيه من الذم فقد بينا ضعفه»: the weakness of the reports against him
DEFENCE_PRE = re.compile(r'(?<![ء-ي])(?:بينا|بينت|فقد|الذم|ذمه|في ذمه|طعن|الطعن|القدح)\s+(?:\S+\s+){0,2}$')


def scope(e, nt):
    """(start, end) of the normalized text that speaks about the man himself"""
    b = e['book']
    if b == 'kashshi':
        return None
    lim = HEAD_LEN.get(b)
    if lim is None:
        return (0, min(len(nt), 250))
    # نقد الرجال and طرائف المقال quote one source after another about the same man, so only the length limits them
    m = HEAD_END.search(nt, 12) if b not in ('naqd', 'taraif') else None
    end = min(m.start() if m else len(nt), lim)
    return (0, end)



# السيد الخوئي argues with every source before he gives his own word, so only his own conclusion about the man counts:
# «وكيف كان فالرجل ثقة»، «فالرجل مجهول الحال»، «والمتحصل أن الرجل لم تثبت وثاقته»، «ثقة، لأنه من مشايخ النجاشي».
# What he quotes («قال النجاشي: "…ثقة"») and what he says of a route or of another man in the entry never counts.
KA, KZ = r'(?<![ء-ي])', r'(?![ء-ي])'


def kh_nz(s):
    s = re.sub('[إأآ]', 'ا', s).replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'[\u064B-\u0652\u0640]', '', s)


KH_LEAD = (r'(?:وكيف\s+كان|والمتحصل|فالمتحصل|المتحصل|فتحصل|والحاصل|فالحاصل|فالنتيجه|والنتيجه|فالصحيح|والصحيح|وعليه|'
           r'وعلي\s+ذلك|وعلي\s+هذا|اذن|اذا|فالظاهر|والظاهر|الظاهر|ثم|نعم|وبذلك|فلا\s+بد|فلابد|وعلي\s+كل\s+تقدير|'
           r'وعلي\s+كل\s+حال|وعلي\s+اي\s+حال|علي\s+كل\s+تقدير|مما\s+ذكرناه|مما\s+ذكرنا)?')
KH_LEAD1 = (r'(?:وكيف\s+كان|والمتحصل|فالمتحصل|فتحصل|والحاصل|فالنتيجه|والنتيجه|فالصحيح|وعليه|وعلي\s+ذلك|وعلي\s+هذا|اذن|'
            r'وعلي\s+كل\s+تقدير|وعلي\s+كل\s+حال|وعلي\s+اي\s+حال|علي\s+كل\s+تقدير)')
KH_LEAD2 = r'^\W*' + KH_LEAD1 + r'\s*[،,]?\s*(?:ف|و)?هو\s+'
KH_HEAD = (r'^\W*(?:' + KH_LEAD + r'\s*[،,]?\s*)?(?:(?:من|مما)\s+\S+\s+(?:ذكرناه|ذكرنا|تقدم)\s*[:،,]?\s*)?(?:ان\s+)?'
           r'(?:فالرجل|والرجل|الرجل|ان\s+الرجل)\s+(?:علي\s+كل\s+تقدير\s*[،,]?\s*)?')
KH_RULES = [(re.compile(rx), lab, kind) for rx, lab, kind in [
    (KH_HEAD + r'(?:من\s+)?الثقات\s+الاجلاء', 'ثقة جليل', 'tawthiq'),
    (KH_HEAD + r'(?:من\s+)?(?:الثقات|ثقه)' + KZ, 'ثقة', 'tawthiq'),
    (KH_HEAD + r'ممدوح' + KZ, 'ممدوح', 'madh'),
    (KH_HEAD + r'من\s+الحسان', 'ممدوح (من الحسان)', 'madh'),
    (KH_HEAD + r'(?:لم\s+تثبت\s+وثاقته|غير\s+ثابت\s+الوثاقه)', 'لم تثبت وثاقته', 'majhul'),
    (KH_HEAD + r'مجهول' + KZ, 'مجهول', 'majhul'),
    (KH_HEAD + r'ضعيف' + KZ, 'ضعيف', 'jarh'),
    # «وكيف كان فهو مجهول الحال»: «هو» after one of his concluding words
    (KH_LEAD2 + r'(?:ثقه|من\s+الثقات)' + KZ, 'ثقة', 'tawthiq'),
    (KH_LEAD2 + r'ممدوح' + KZ, 'ممدوح', 'madh'),
    (KH_LEAD2 + r'(?:لم\s+تثبت\s+وثاقته|غير\s+ثابت\s+الوثاقه)', 'لم تثبت وثاقته', 'majhul'),
    (KH_LEAD2 + r'مجهول' + KZ, 'مجهول', 'majhul'),
    (KH_LEAD2 + r'ضعيف' + KZ, 'ضعيف', 'jarh'),
    (r'^\W*' + KH_LEAD1 + r'\s*[،,]?\s*فلم\s+تثبت\s+وثاقته', 'لم تثبت وثاقته', 'majhul'),
    (r'^\W*(?:' + KH_LEAD1 + r'\s*[،,]?\s*)?(?:فلا|لا)\s+يمكن(?:نا)?\s+الحكم\s+بوثاقته', 'لم تثبت وثاقته', 'majhul'),
    (r'(?:^|فالنتيجه\s+ان\s+الرجل\s+|ممن\s+)(?:فلا|لا)\s+(?:ينبغي\s+)?(?:التوقف|الاشكال|الريب|الشك|كلام\s+ولا\s+اشكال)\s+في\s+وثاقته', 'ثقة', 'tawthiq'),
    (r'^\W*(?:ف|و)?(?:لا|فلا)\s+اشكال\s+في\s+وثاقته', 'ثقة', 'tawthiq'),
    # the opening of his entry for النجاشي's teachers
    (r'^\W*(?:وهو\s+)?ثقه\s*[،,]?\s*(?:لانه|فانه)\s+من\s+مشايخ', 'ثقة (من مشايخ النجاشي)', 'tawthiq'),
    # «تقدم توثيقه عن النجاشي في ترجمة ابنه…»: a source's word about him, given in another man's entry
    (r'^\W*(?:و|وقد\s+)?(?:تقدم|ياتي|سياتي)\s+توثيقه\s+(?:صريحا\s*[،,]?\s*)?(?:عن|في)', 'ثقة (وثّقه غيره في ترجمة رجل آخر)', 'tawthiq'),
]]
KH_DETAIL = [(re.compile(r'لوقوعه\s+في\s+اسناد\s+تفسير\s+(?:علي\s+بن\s+ابراهيم|القمي)'), 'ثقة (لوقوعه في أسناد تفسير القمي)')]


def khoei_rulings(text):
    t = re.sub(r'"[^"]{0,2000}"', ' ', text)
    out, seen = [], set()
    for sent in re.split(r'(?<=[.؛:])\s', t):
        segs = re.split(r'(?<=[،,])\s', sent)
        for j, seg in enumerate(segs):
            ns = kh_nz(' '.join(segs[j:])).strip()  # from this clause to the end of the sentence
            for rx, lab, kind in KH_RULES:
                m = rx.search(ns)
                if not m or lab in seen or any(r['k'] == kind for r in out):  # one ruling of each kind
                    continue
                if re.search(KA + r'(?:لو|ان\s+كان|اذا\s+كان)' + KZ, ns[:m.end()]):  # «لو كان الرجل ثقة»
                    continue
                before = kh_nz(sent)[:max(0, kh_nz(sent).find(ns))]
                if re.search(KA + r'(?:بناء\s+علي|علي\s+تقدير(?!\s+كل)|ان\s+صح|ان\s+ثبت)' + KZ, before[-120:]):
                    continue  # «نعم بناء على اتحاده مع محمد بن عمر، فالرجل ممدوح»
                if re.search(r'مع\s+الغض\s+عن\s+ذلك', before[-60:]) and re.search(r'فضلا\s+عن', ns[m.end():m.end() + 40]):
                    continue  # «لا ريب في جلالته… ومع الغض عن ذلك، لا يمكن الحكم بوثاقته فضلا عن جلالته»
                if kind != 'tawthiq' and re.search(KA + r'(?:الا\s+ان|لكن|ولكن)' + KZ, kh_nz(sent)[kh_nz(sent).find(ns) + m.end():][:160]):
                    continue  # «الرجل لم يوثق… إلا أن وجوده في أسناد تفسير القمي كاف»
                for drx, dlab in KH_DETAIL:
                    if lab == 'ثقة' and drx.search(ns[m.end():m.end() + 60]):
                        lab = dlab
                seen.add(lab)
                c = sent.strip()
                out.append({'t': lab, 'k': kind, 'c': c if len(c) <= 260 else c[:260].rsplit(' ', 1)[0] + '…', 'w': seg.strip().rstrip('،,').strip()})
                break
    return out

def khoei_cap(text, cap=1500):
    """the head of his entry, then his own conclusions about the man, which often come at its end, so a capped
    entry still holds what khoei_rulings reads in it"""
    if len(text) <= cap:
        return text
    head = text[:cap].rsplit(' ', 1)[0]
    tail = [r['c'].rstrip('…') for r in khoei_rulings(text) if r['c'].rstrip('…') not in head]
    # «[…].» closes a sentence, so each conclusion starts one of its own again
    return head + ' […]. ' + ''.join(t + ' […]. ' for t in tail) + '(بقية الترجمة في «' + BOOK_INFO['khoei'][0] + '» في المكتبة)'


def rulings_for(e):
    if e['book'] == 'khoei':
        return khoei_rulings(e['text'])
    nt, idx = norm_map(e['text'])
    spans = []
    if e['book'] == 'kashshi':
        spans = [(m.start(), min(len(nt), m.end() + 140)) for m in KASHSHI_SAY.finditer(nt)]
    else:
        sc = scope(e, nt)
        if sc:
            spans = [sc]
            if e['book'] in ('khulasa', 'ibndawud'):
                # العلامة and ابن داود quote the rijal men of الكشي about the man: «قال الكشي: قال محمد بن مسعود: … فقال: ثقة»
                spans += [(m.start(), min(len(nt), m.end() + 140)) for m in KASHSHI_SAY.finditer(nt, sc[1])]
    if not spans:
        return []
    found, seen, masked = [], set(), []
    # reported only when the book answers it about him («ضعّفه القميون، وهو ثقة»); a bare «ضعّفه أصحابنا» is النجاشي's own way of weakening a man
    rep = REPORTED.search(nt, 0, spans[0][1]) if e['book'] != 'kashshi' else None
    reported = bool(rep and re.search(r'(?<![ء-ي])ثقه(?![ء-ي])', nt[rep.start():spans[0][1]]))
    for rx, lab, kind in TERM_RX:
        if lab in seen:
            continue
        m = None
        for (s0, s1) in spans:
            for mm in rx.finditer(nt, s0, s1):
                if any(a <= mm.start() < b2 for a, b2 in masked):
                    continue
                pre = nt[max(0, mm.start() - 24):mm.start()]
                post = nt[mm.end():mm.end() + 12]
                if kind == 'jarh' and (NOT_MAN.search(pre) or NOT_MAN_AFTER.match(post)):
                    continue
                if lab == 'ثقة' and re.search(r'(?<![ء-ي])(?:عن|من|الي|علي)\s+$', pre) and not re.search(r'(?<![ء-ي])و?كان\s+علي\s+$', pre):  # «روى عن ثقة»
                    continue
                if KIN_PRE.search(pre):
                    continue
                if lab == 'ضعيف' and nt[mm.start():mm.end()].startswith('ضعف') and DEFENCE_PRE.search(pre):
                    continue
                if lab in ('ضعيف', 'غير ثقة') and reported and kind == 'jarh' and 'ضعيف' != lab:
                    pass
                m = mm
                break
            if m:
                break
        if not m:
            continue
        pre_m = nt[max(0, m.start() - 24):m.start()]
        if kind == 'jarh' and SAID_PRE.search(pre_m) and e['book'] != 'ghadairi':
            kind = 'reported'
        if lab == 'ضعيف' and reported and nt[m.start():m.end()].startswith('ضعف'):
            # «ضعّفه القميون» reported, then answered with «وهو ثقة»: keep it as information, not as his weakening
            kind = 'reported'
            lab = 'ضعّفه بعضهم'
        seen.add(lab)
        masked.append((m.start(), m.end()))
        a, b = idx[m.start()], idx[m.end() - 1] + 1
        lo = max(0, a - 60); hi = min(len(e['text']), b + 40)
        lo = e['text'].rfind(' ', 0, lo) + 1 if lo else 0
        sp = e['text'].find(' ', hi); hi = sp if sp != -1 else len(e['text'])
        found.append({'t': lab, 'k': kind, 'c': ('…' if lo else '') + e['text'][lo:hi].strip() + ('…' if hi < len(e['text']) else ''),
                      'w': e['text'][a:b], 'at': m.start()})
    # «غير ثقة» covers the «ثقة» inside it
    if any(f['t'] == 'غير ثقة' for f in found):
        g = [f for f in found if f['t'] == 'غير ثقة'][0]
        found = [f for f in found if not (f['t'] == 'ثقة' and abs(f['at'] - g['at']) < 12)]
    if e['book'] == 'ibndawud':
        # Ibn Dawud quotes his sources by sign: «[غض] ضعيف … [جش] ثقة» — the ruling is that source's
        for m in re.finditer(r'\[\s*(جش|ست|جخ|كش|غض|قي|عق|قد)\s*\]', nt):
            for f in found:
                if f['at'] > m.start():
                    f['via'] = {'جش': 'najashi', 'ست': 'tusi_fihrist', 'جخ': 'tusi_rijal', 'كش': 'kashshi', 'غض': 'ghadairi'}.get(m.group(1), 'ibndawud')
    for f in found:
        f.pop('at', None)
    return found


SECTION_VERDICT = {
    ('khulasa', 'القسم الأول'): ('في القسم الأول: ممن اعتمد عليه', 'tawthiq'),
    ('khulasa', 'القسم الثاني'): ('في القسم الثاني: ممن توقف فيه أو ضعّفه', 'section'),
    ('ibndawud', 'الجزء الأول'): ('في الجزء الأول: الممدوحون', 'madh'),
    ('ibndawud', 'الجزء الثاني'): ('في الجزء الثاني: المجروحون والمجاهيل', 'section'),
}

# ---------- 4. teachers, students, companions of the Imams ----------
IMAMS = [
    (r'رسول الله|النبي', 'رسول الله ﷺ'),
    (r'امير المومنين|علي بن ابي طالب', 'أمير المؤمنين علي (ع)'),
    (r'الحسن بن علي بن ابي طالب|ابي محمد الحسن بن علي', 'الإمام الحسن (ع)'),
    (r'الحسين بن علي', 'الإمام الحسين (ع)'),
    (r'علي بن الحسين', 'الإمام السجاد (ع)'),
    (r'ابي جعفر الثاني|محمد بن علي الثاني|الجواد', 'الإمام الجواد (ع)'),
    (r'ابي جعفر|الباقر', 'الإمام الباقر (ع)'),
    (r'ابي عبد الله|جعفر بن محمد|الصادق', 'الإمام الصادق (ع)'),
    (r'ابي الحسن الثالث|ابي الحسن العسكري|علي بن محمد|الهادي', 'الإمام الهادي (ع)'),
    (r'ابي الحسن الثاني|الرضا|علي بن موسي', 'الإمام الرضا (ع)'),
    (r'ابي الحسن موسي|ابي الحسن الاول|ابي ابراهيم|موسي بن جعفر|الكاظم|ابي الحسن', 'الإمام الكاظم (ع)'),
    (r'ابي محمد|العسكري|الحسن بن علي', 'الإمام العسكري (ع)'),
]
IMAM_RX = [(re.compile(r'^(?:' + rx + ')'), name) for rx, name in IMAMS]
TUSI_SECTION_IMAM = [
    ('النبي', 'رسول الله ﷺ'), ('أمير المؤمنين', 'أمير المؤمنين علي (ع)'),
    ('الحسن بن علي عليهما', 'الإمام الحسن (ع)'), ('الحسين بن علي', 'الإمام الحسين (ع)'),
    ('علي بن الحسين', 'الإمام السجاد (ع)'), ('محمد بن علي بن الحسين', 'الإمام الباقر (ع)'),
    ('الصادق', 'الإمام الصادق (ع)'), ('الكاظم', 'الإمام الكاظم (ع)'), ('الرضا عليهما', 'الإمام الرضا (ع)'),
    ('محمد بن علي الثاني', 'الإمام الجواد (ع)'), ('علي بن محمد', 'الإمام الهادي (ع)'),
    ('الحسن بن علي بن محمد', 'الإمام العسكري (ع)'),
]


def imam_of(name_norm):
    for rx, nm in IMAM_RX:
        if rx.match(name_norm):
            return nm
    return None


NAME_AFTER = r'((?:(?:ابي|ابو|ام) )?(?:عبد )?[ء-ي]+(?: (?:بن|ابن) (?:(?:ابي|ابو) )?(?:عبد )?[ء-ي]+){0,4})'
RX_FROM = re.compile(r'(?<![ء-ي])روي عن ' + NAME_AFTER)
RX_TO = re.compile(r'(?<![ء-ي])روي عنه ' + NAME_AFTER)
RX_ISNAD = re.compile(r'عن ' + NAME_AFTER + r' عنه(?![ء-ي])')
STOP = {'ثلاثين', 'عشرين', 'اربعين', 'خمسين', 'مايه', 'الف', 'السماع', 'الحديث', 'ابيه', 'جماعه', 'عده', 'اصحابنا', 'بعض', 'الايمه', 'رجل', 'غير', 'جميع', 'ابن', 'كتاب', 'كتبه'}


def clean_link(n):
    n = re.sub(r' (?:و|ثم|قال|له|وله|كتاب|وكان|كان)(?: .*)?$', '', n).strip()
    return n


CODE_IMAM = {'ل': 'رسول الله ﷺ', 'ي': 'أمير المؤمنين علي (ع)', 'ن': 'الإمام الحسن (ع)', 'سين': 'الإمام الحسين (ع)',
             'ين': 'الإمام السجاد (ع)', 'قر': 'الإمام الباقر (ع)', 'ق': 'الإمام الصادق (ع)', 'ظم': 'الإمام الكاظم (ع)',
             'ضا': 'الإمام الرضا (ع)', 'ج': 'الإمام الجواد (ع)', 'دي': 'الإمام الهادي (ع)', 'كر': 'الإمام العسكري (ع)'}
RX_CODES_BR = re.compile(r'\[([^\]]{1,30})\]')
RX_CODES_Q = re.compile(r'"\s*([^"\s]{1,3})\s*"')
RX_JAMI_TO = None


def code_imams(e):
    out = []
    if e['book'] == 'jami':
        head = e['text'].split('(مح)')[0].split('(س)')[0]
        for m in RX_CODES_BR.finditer(head):
            for c in re.split(r'[.\s]+', m.group(1)):
                if c in CODE_IMAM: out.append(CODE_IMAM[c])
    elif e['book'] == 'taraif':
        for m in RX_CODES_Q.finditer(e['text'][:400]):
            if m.group(1) in CODE_IMAM: out.append(CODE_IMAM[m.group(1)])
    return out


def links_for(e):
    global RX_JAMI_TO
    nt = norm(e['text'])
    teach, stud, imams = [], [], []
    for m in RX_FROM.finditer(nt):
        n = clean_link(m.group(1))
        im = imam_of(n)
        if im:
            imams.append(im)
        elif n.split()[0] not in STOP and len(n.split()) >= 2:
            teach.append(n)
    subj = chain(norm(e['name']))[0]
    rx_subj = None
    if len(subj) >= 2:
        rx_subj = re.compile(r'(?:عن|حدثنا|حدثني) ' + NAME_AFTER + r' (?:عن|قال حدثنا|قال حدثني) ' + re.escape(' بن '.join(subj[:2])) + r'(?![\u0621-\u064A])')
    for rx in (RX_TO, RX_ISNAD, rx_subj):
        if rx is None:
            continue
        for m in rx.finditer(nt):
            n = clean_link(m.group(1))
            if n.split()[0] not in STOP and len(n.split()) >= 2 and not imam_of(n):
                stud.append(n)
    imams += code_imams(e)
    if e['book'] == 'jami':
        if RX_JAMI_TO is None:
            RX_JAMI_TO = re.compile(r'(?<![ء-ي])عنه ' + NAME_AFTER + r' (?:في|و?عن|مرتين|جميعا)(?![ء-ي])')
        for m in RX_JAMI_TO.finditer(nt):
            n = clean_link(m.group(1))
            if n.split()[0] not in STOP and len(n.split()) >= 2 and not imam_of(n):
                stud.append(n)
    if e['book'] == 'tusi_rijal':
        for frag, nm in TUSI_SECTION_IMAM:
            if frag in e['section'] and 'لم يرو' not in e['section']:
                imams.append(nm)
                break
    return teach, stud, imams


# ---------- 5. assemble ----------
CUT = re.compile(r'\s(?:أخبرنا|أخبرني|حدثنا|حدثني|قال|روى|له|وله|كان|وكان|ذكره|من أصحاب|ثقة|ضعيف|ق|م|ين|قر|لم|بال[^\s]*|بضم|بفتح|بكسر|بنقطة|بنقطتين|بالنون)(?=\s|$)')


def tidy_name(s):
    s = re.sub(r'\s*[\(\[].*?[\)\]]\s*', ' ', s)
    s = CUT.split(' ' + s, maxsplit=1)[0]
    s = re.split(r'[،,]\s*(?:ب|و?اسمه|يكنى|يقال)', s, maxsplit=1)[0]
    s = re.sub(r'\s+', ' ', s).strip(' ،,-')
    words = s.split()
    return ' '.join(words[:10]) if words else s

BOOK_ORDER = list(BOOK_INFO)


def sect_counts(r):
    """a sect label (واقفي، زيدي…) goes on the narrator only from the books' own word about him. الكشي's stories and the
    commentaries (الوحيد، الكرباسي، الداماد…) mention other men's sects while they argue, so they never set it;
    جامع الرواة and التحرير count only when the label opens his entry («أحمد بن الحرث الأنماطي واقفي»)"""
    if r['b'] == 'kashshi':
        return False
    if r['b'] in NO_VERDICT:
        return r['b'] in ('jami', 'tahrir') and not r['c'].startswith('…')
    return True

# The books do not weigh the same. The verdict follows the oldest authorities first (النجاشي، الطوسي);
# العلامة، ابن داود and ابن الغضائري come next, and the later books only when the earlier ones say nothing.
# الكشي's narrations and the commentaries argue over the others, so they never decide it.
TIERS = [('najashi', 'tusi_fihrist', 'tusi_rijal'), ('khulasa', 'ibndawud', 'ghadairi'),
         ('naqd', 'taraif', 'idah', 'maalim', 'muntajab', 'amal', 'tatmim', 'takmila', 'darajat'),
         ('khoei',)]  # السيد الخوئي's own conclusion, when no earlier book judges the man
WHO = {'najashi': 'النجاشي', 'tusi_fihrist': 'الطوسي', 'tusi_rijal': 'الطوسي', 'khulasa': 'العلامة', 'ibndawud': 'ابن داود',
       'ghadairi': 'ابن الغضائري', 'kashshi': 'الكشي', 'khoei': 'السيد الخوئي'}


def verdict_of(rul):
    """(verdict, note): the verdict from the highest tier that says something, and who disagreed below it"""
    by_tier = []
    for tier in TIERS:
        ks = {}
        for r in rul:
            src = r.get('via') or r['b']
            if r.get('sec') or src not in tier or r['k'] not in ('tawthiq', 'jarh', 'madh', 'majhul'):
                continue
            ks.setdefault(r['k'], set()).add(WHO.get(src, BOOK_INFO.get(src, (src,))[0]))
        by_tier.append(ks)
    note = ''
    for t, ks in enumerate(by_tier):
        if 'tawthiq' in ks and 'jarh' in ks:
            return 'مختلف فيه', 'وثّقه ' + '، '.join(sorted(ks['tawthiq'])) + ' وضعّفه ' + '، '.join(sorted(ks['jarh']))
        if 'tawthiq' in ks or 'jarh' in ks:
            v = 'ثقة' if 'tawthiq' in ks else 'ضعيف'
            other = 'jarh' if v == 'ثقة' else 'tawthiq'
            below = sorted({w for k2 in by_tier[t + 1:] for w in k2.get(other, ())})
            if below:
                note = ('ضعّفه ' if other == 'jarh' else 'وثّقه ') + '، '.join(below[:3])
            return v, note
    for ks in by_tier:
        if 'madh' in ks:
            return 'ممدوح', ''
    for ks in by_tier:
        if 'majhul' in ks:
            return 'مجهول', ''
    return 'لم يُذكر فيه حكم', ''
# ---------- 4b. merge the same man listed twice ----------
# Clustering by name leaves some men in two groups: the same full name twice, or a bare name («صفوان بن يحيى»)
# beside the full one («صفوان بن يحيى أبو محمد البجلي…»). A book that gives every man one entry (النجاشي، الفهرست،
# ابن الغضائري، نقد الرجال) tells them apart: two groups that both have an entry there are two men.
ONE_ENTRY = {'najashi', 'tusi_fihrist', 'ghadairi', 'naqd'}


def disp(es):
    es = sorted(es, key=lambda x: (BOOK_ORDER.index(x['book']), x['n'] or 0))
    cand = [x['name'] for x in es if x['book'] in ('najashi', 'tusi_fihrist', 'khulasa', 'tusi_rijal', 'ibndawud', 'naqd')] or [es[0]['name']]
    return tidy_name(max(cand, key=lambda s: (len(norm(s).split()) <= 9, len(s))))


def books_of(k):
    return {x['book'] for x in groups[k]} & ONE_ENTRY


def nname(s):
    return re.sub(r'\s+', ' ', re.sub(r'[^ء-ي ]', ' ', norm(s).replace(' ابن ', ' بن '))).strip()


dname = {k: nname(disp(es)) for k, es in groups.items()}
# not a man: headings and fragments that came out as names
for k in [k for k, n in dname.items() if not n or n.startswith('عليه') or n in ('عليه السلام', 'السلام') or len(n) < 4]:
    groups.pop(k); dname.pop(k)
merged = 0
by_name = defaultdict(list)
for k, n in dname.items():
    by_name[n].append(k)
for n, ks in by_name.items():
    ks.sort(key=lambda k: -len(groups[k]))
    head = ks[0]
    for k in ks[1:]:
        if k in groups and not (books_of(head) & books_of(k)):
            groups[head].extend(groups.pop(k)); dname.pop(k); merged += 1
# a bare name joins the one fuller name that starts with it
fuller = defaultdict(set)
for k, n in dname.items():
    t = n.split()
    for j in range(3, len(t)):
        fuller[' '.join(t[:j])].add(k)
for k, n in list(dname.items()):
    if k not in groups or len(n.split()) > 3:
        continue
    live = [t for t in fuller.get(n, ()) if t in groups and t != k and not re.search(r' و\S+ بن ', dname[t])]
    if len(live) > 1:  # «إبراهيم بن هاشم»: of «… القمي» and «… العباسي», the main books know only the first
        live = [t for t in live if {x['book'] for x in groups[t]} & {'najashi', 'tusi_fihrist', 'ghadairi', 'khulasa'}]
    if len(live) == 1 and not (books_of(live[0]) & books_of(k)):
        groups[live[0]].extend(groups.pop(k)); dname.pop(k); merged += 1
# the same man under a bare name or a name with a stray tail («جميل بن دراج ودراج», «… رواية الكليني والصدوق»):
# join him to the one group of that name that the main books (النجاشي، الفهرست، الغضائري، الخلاصة) know
PRIM = {'najashi', 'tusi_fihrist', 'ghadairi', 'khulasa'}
COMMENT = {'iklil', 'wahid', 'damad', 'tahrir', 'jami', 'kashshi'}
by_chain = defaultdict(list)
for k, n in dname.items():
    ch, rest = chain(n)
    if len(ch) >= 2:
        by_chain[' بن '.join(ch[:2])].append(k)
for base, ks in by_chain.items():
    main = [k for k in ks if k in groups and {x['book'] for x in groups[k]} & PRIM]
    # two main groups where one name is the start of the other («محمد بن أبي عمير زياد» / «… زياد بن عيسى الأزدي»)
    main.sort(key=lambda k: len(dname[k]))
    for i, a1 in enumerate(main):
        for b1 in main[i + 1:]:
            if a1 in groups and b1 in groups and (dname[b1] + ' ').startswith(dname[a1] + ' ') and not (books_of(a1) & books_of(b1)):
                groups[b1].extend(groups.pop(a1)); dname.pop(a1); merged += 1
                break
    main = [k for k in main if k in groups]
    if len(main) != 1:
        continue
    m0 = main[0]
    for k in ks:
        if k == m0 or k not in groups:
            continue
        bk = {x['book'] for x in groups[k]}
        ch, rest = chain(dname[k])
        bare = len(ch) == 2 and not rest
        if (bare or bk <= COMMENT) and not (books_of(m0) & books_of(k)):
            groups[m0].extend(groups.pop(k)); dname.pop(k); merged += 1
print('merged duplicates', merged)
# two men of one name that the grouping put together (علي بن حسان الواسطي / الهاشمي): see split.py
import sys  # noqa: E402
sys.path.insert(0, str(HERE))
import split  # noqa: E402
import fixes  # noqa: E402
split.split_groups(groups, dname, nname)

narrators = []
for key, es in groups.items():
    es.sort(key=lambda x: (BOOK_ORDER.index(x['book']), x['n'] or 0))
    # display name: the longest name among the early books, trimmed
    cand = [x['name'] for x in es if x['book'] in ('najashi', 'tusi_fihrist', 'khulasa', 'tusi_rijal', 'ibndawud', 'naqd')] or [es[0]['name']]
    name = max(cand, key=lambda s: (len(norm(s).split()) <= 9, len(s)))
    name = tidy_name(name)
    rul, teach, stud, imams = [], [], [], []
    for x in es:
        for r in rulings_for(x):
            r['b'] = x['book']
            rul.append(r)
        for (book, frag), (lab, kind) in SECTION_VERDICT.items():
            if x['book'] == book and frag in x['section']:
                rul.append({'t': lab, 'k': kind, 'b': book, 'c': '', 'w': '', 'sec': 1})
        t, s, im = links_for(x)
        teach += t; stud += s; imams += im
    rul = split.own_rulings(key, rul)
    rul = fixes.own_rulings(name, rul)  # rulings checked by hand: see fixes.py
    verdict, note = fixes.own_verdict(name, *verdict_of(rul))
    seen_r, uniq = set(), []
    for r in rul:
        if (r['t'], r['b']) not in seen_r:
            seen_r.add((r['t'], r['b'])); uniq.append(r)
    rul = uniq
    madh = sorted({r['t'] for r in rul if r['k'] == 'madhhab' and sect_counts(r)})
    dedup = lambda xs: list(dict.fromkeys(xs))
    narrators.append({
        'name': name,
        'key': key,
        'v': verdict,
        'vn': note,
        'm': madh,
        'imams': dedup(imams),
        'teach': dedup(teach)[:60],
        'stud': dedup(stud)[:80],
        'r': rul,
        'e': [{'b': x['book'], 'n': x['n'], 's': x['section'],
               't': khoei_cap(x['text']) if x['book'] == 'khoei' else x['text'] if x['book'] not in LONG_CAP or len(x['text']) <= LONG_CAP[x['book']] else x['text'][:LONG_CAP[x['book']]].rsplit(' ', 1)[0] + ' … (بقية الترجمة في «' + BOOK_INFO[x['book']][0] + '» في المكتبة)'} for x in es],
    })

# resolve teacher/student names to narrator ids where the match is unambiguous
narrators.sort(key=lambda d: norm(d['name']))
for i, d in enumerate(narrators):
    d['id'] = i
# ---------- 4c. pages that hold two men of one name: see homonyms.py ----------
# each man gets his own page; the new pages go at the end of the list, so no id moves
import homonyms  # noqa: E402
for page, new in homonyms.split_pages(narrators):
    for d in {id(x): x for x in [page] + new}.values():
        homonyms.assemble(d, globals())
index = defaultdict(set)
for d in narrators:
    nn = norm(d['name'])
    ch, _ = chain(nn)
    for L in (2, 3, 4):
        if len(ch) >= L:
            index[' بن '.join(ch[:L])].add(d['id'])
    index[' '.join(nn.split()[:3])].add(d['id'])


def resolve(n):
    ch, _ = chain(n)
    for L in (4, 3, 2):
        if len(ch) >= L:
            hit = index.get(' بن '.join(ch[:L]))
            if hit:
                return next(iter(hit)) if len(hit) == 1 else None
    return None


for d in narrators:
    d['teach'] = [[n, resolve(n)] for n in d['teach']]
    d['stud'] = [[n, resolve(n)] for n in d['stud']]
# students found the other way round: if A names B as a teacher, B gets A as a student
for d in narrators:
    for n, tid in d['teach']:
        if tid is not None and tid != d['id']:
            o = narrators[tid]
            if all(x[1] != d['id'] for x in o['stud']):
                o['stud'].append([d['name'], d['id']])
    for n, sid in d['stud']:
        if sid is not None and sid != d['id']:
            o = narrators[sid]
            if all(x[1] != d['id'] for x in o['teach']):
                o['teach'].append([d['name'], d['id']])

# the owner's rule: a narrator whose own name carries «عليه السلام» is «ثقة», with no sect label
import sys  # noqa: E402
sys.path.insert(0, str(HERE))
import salam  # noqa: E402
salam.apply(narrators)

out = {
    'v': 1,
    'books': {k: {'title': v[0], 'by': v[1], 'd': v[2]} for k, v in BOOK_INFO.items()},
    'source': 'نصوص الكتب من مشروع OpenITI المفتوح (github.com/OpenITI)',
    'n': narrators,
}
for d in narrators:
    d.pop('key', None)
(HERE / 'rawi.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
from collections import Counter
print('narrators', len(narrators), 'entries', sum(len(d['e']) for d in narrators))
print(Counter(d['v'] for d in narrators))
print('multi-book', sum(1 for d in narrators if len({e['b'] for e in d['e']}) > 1))
print('size', (HERE / 'rawi.json').stat().st_size)
