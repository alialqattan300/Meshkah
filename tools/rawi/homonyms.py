"""Pages that hold two or more men of one name, and how their entries are told apart.

النجاشي، الفهرست and ابن الغضائري give each man one entry, so a page with two of their entries for different men
(«الحسن بن الحسين اللؤلؤي» and «الحسن بن الحسين بن الحسن الجحدري») is two men that the name grouping in build.py
put together. Their rulings and sects then mix: the page of الإمام الباقر held الصدوق's entry, «علي بن أبي حمزة
الثمالي» held البطائني's.

For each such page, every main entry names a man by the words of its head that the others don't share (a nisba, a
kunya, a grandfather). Two main entries with the same words are one man listed twice. Every other entry on the page
goes to the man whose words its own head holds, the head being the start of the entry, where the books name the man;
an entry that names none of them stays with the page's own man. The page keeps its id and name for the man whose name
it already bears, and each other man gets a new page at the end of the list, so no existing id moves.

MEN fixes pages the words alone get wrong: the page's men by name, each with the words that mark his entries
(the first is the man who keeps the page). SKIP lists pages that are one man after all.

    python3 tools/rawi/homonyms.py data/rawi.json      # split the pages, then redo rulings and links
"""
import collections, json, re, sys
from pathlib import Path

ONE = ('najashi', 'tusi_fihrist', 'ghadairi')
HEAD_WORDS = 12
DIAC = re.compile('[ؐ-ًؚ-ٰٟۖ-ۭـ]')
STOP = set('''بن ابن ابو ابي ابا ام عبد له كتاب كتب كوفي ثقه روي عن عنه من اصحاب اصحابنا ضعيف وهو هو في يكني
كان قال الله عليه السلام عليهما عليهم مولي مولاهم اخبرنا اخبرني حدثنا حدثني به رويناه بالاسناد الاول بهذا الاسناد
الاسناد اخبرنا جماعه و ذكره ذكر قر ق م ضا ين لم جخ جش ست كش غض صه د ي ل ج دي ري سين ن ظم الا انه هذا وقيل يقال
اسمه الشيخ السيد بالجيم بالحاء بالخاء المعجمه المهمله المفتوحه المضمومه المكسوره الساكنه'''.split())

# pages that are one man listed twice in one book: nothing to split
SKIP = {
    'سعيد بن جناح الأزدي مولاهم',  # النجاشي ذكره مرتين، وهو رجل واحد
    'عيسى بن عبد الله الهاشمي',  # العلوي العمري هو الهاشمي، والكتب ما تفرّق بينهم بوضوح
    'إبراهيم بن صالح الأنماطي الأسدي',  # مختلف فيه: رجل أو رجلان، والقرار لصاحب البرنامج
}

# hand rules: page name -> men, each (display name, regex on the head of his entries); the first keeps the page
# the regexes run on the normalized first words of an entry; the man whose words come first takes it (on a tie, the later man)
MEN = {
    'أحمد بن الحسن الأسفرائيني أبو العباس المفسر الضرير': [
        ('أحمد بن الحسن الأسفرائيني أبو العباس المفسر الضرير', r'الاسفرا|الضرير|المفسر'),
        ('أحمد بن الحسن بن إسماعيل بن شعيب بن ميثم التمار', r'ميثم|الميثمي|شعيب|واقفي|واقفا')],
    'أحمد بن محمد بن عبيد الله الأشعري القمي': [
        ('أحمد بن محمد بن عبيد الله الأشعري القمي', r'الاشعري|القمي'),
        ('أحمد بن محمد بن عبيد الله بن الحسن بن عياش الجوهري', r'عياش|الجوهري|اضطرب'),
        ('أحمد بن محمد بن سعيد بن عبد الرحمن الهمداني ابن عقدة', r'سعيد|عقده|جارودي|زيدي|عجلان|عبد الرحمن')],
    'الحسن بن محمد بن سماعة الكوفي': [
        ('الحسن بن محمد بن سماعة الكوفي', r'سماعه|واقف'),
        ('الحسن بن محمد الحضرمي', r'الحضرمي')],
    'علي بن الحسين بن موسى بن بابويه القمي': [
        ('علي بن الحسين بن موسى بن بابويه القمي', r'بابويه|القمي'),
        ('علي بن الحسين بن موسى الموسوي أبو القاسم المرتضى', r'المرتضي|علم الهدي|بن موسي بن محمد|الموسوي')],
    'محمد بن جرير': [
        ('محمد بن جرير', r'التاريخ|عامي'),
        ('محمد بن جرير بن رستم الطبري الآملي', r'رستم|الاملي|الكبير|ليس بصاحب')],
    'محمد بن سليمان بن عبد الله الأصبهاني الكوفي': [
        ('محمد بن سليمان بن عبد الله الأصبهاني الكوفي', r'الاصفهاني|الاصبهاني'),
        ('محمد بن سليمان بن عبد الله الديلمي', r'الديلمي|ديلمي')],
    'محمد بن علي بن إبراهيم الهمذاني أبو جعفر': [
        ('محمد بن علي بن إبراهيم الهمذاني أبو جعفر', r'الهمذاني|الهمداني|وكيل'),
        ('محمد بن علي بن إبراهيم بن موسى أبو جعفر القرشي الصيرفي (أبو سمينة)', r'(?<![ء-ي])موسي(?![ء-ي])|سمينه|الصيرفي|القرشي|المقري'),
        ('محمد بن علي بن إبراهيم بن موسى بن جعفر', r'موسي بن جعفر'),
        ('محمد بن علي بن إبراهيم الاسترآبادي', r'الاسترابادي')],
    'الحسن بن راشد': [
        ('الحسن بن راشد', r'ابا علي|ابو علي|المهلب|بغدادي|الجواد'),
        ('الحسن بن راشد مولى بني العباس', r'العباس|المنصور|المهدي|ضعيف جدا')],
    'عبد الله بن أيوب بن راشد الزهري': [
        ('عبد الله بن أيوب بن راشد الزهري', r'راشد|الزهري'),
        ('عبد الله بن أيوب الأسدي الكوفي', r'الاسدي'),
        ('عبد الله بن أيوب القمي', r'^عبد الله بن ايوب القمي')],
    'عمرو بن إلياس البجلي كوفي': [
        ('عمرو بن إلياس البجلي كوفي', r'^$'),
        ('عمرو بن إلياس بن عمرو بن إلياس البجلي', r'الياس بن عمرو|الياس البجلي ايضا')],
    'علي بن أبي حمزة الثمالي': [
        ('علي بن أبي حمزة الثمالي', r'الثمالي|ممدوح'),
        ('علي بن أبي حمزة البطائني الأنصاري', r'البطايني|سالم|لعنه الله|اصل الوقف|المشهور ضعفه')],
    'أحمد بن الحسين بن سعيد بن عثمان القرشي': [
        ('أحمد بن الحسين بن سعيد بن عثمان القرشي', r'عثمان|القرشي'),
        ('أحمد بن الحسين بن سعيد بن حماد بن سعيد بن مهران', r'حماد|(?<![ء-ي])مهران(?![ء-ي])|بالغلو'),
        ('أحمد بن الحسين بن عبيد الله الغضائري', r'عبيد الله بن ابراهيم|الغضايري')],
    'عبد الله بن محمد بن حصين الحصيني الأهوازي': [
        ('عبد الله بن محمد بن حصين الحصيني الأهوازي', r'حصين|الحضيني|الحصيني'),
        ('عبد الله بن محمد الأهوازي', r'ذكر بعض اصحابنا')],
}
MEN_HEAD = 14

# shorter names for the new pages, where the start of the entry runs through a long line of forefathers
RENAME = {
    'أحمد بن علي بن أحمد بن العباس بن محمد بن': 'أحمد بن علي بن أحمد بن العباس النجاشي',
    'أحمد بن محمد بن محمد بن سليمان بن الحسن بن': 'أحمد بن محمد بن محمد بن سليمان أبو غالب الزراري',
    'أحمد بن محمد بن عمرو بن أبي نصر زيد مولى': 'أحمد بن محمد بن عمرو بن أبي نصر البزنطي',
    'جعفر بن محمد بن جعفر بن الحسن بن جعفر بن': 'جعفر بن محمد بن جعفر بن الحسن العلوي أبو عبد الله',
    'الحسين بن علي بن الحسين بن محمد بن يوسف الوزير': 'الحسين بن علي بن الحسين بن محمد بن يوسف الوزير المغربي',
    'عبيد الله بن علي بن أبي شعبة الحلبي مولى بني': 'عبيد الله بن علي بن أبي شعبة الحلبي',
    'عبيد الله بن الفضل بن محمد بن هلال النبهاني أبو': 'عبيد الله بن الفضل بن محمد بن هلال النبهاني',
    'عبيد الله بن أبي زيد أحمد بن يعقوب بن نصر': 'عبيد الله بن أبي زيد أحمد بن يعقوب الأنباري',
    'علي بن محمد بن جعفر بن موسى بن مسرور أبو': 'علي بن محمد بن جعفر بن موسى بن مسرور',
    'علي بن محمد بن عبد الله بن علي بن جعفر': 'علي بن محمد بن عبد الله بن علي بن جعفر العلوي',
    'علي بن محمد بن علي بن عمر بن رباح بن': 'علي بن محمد بن علي بن عمر بن رباح',
    'محمد بن أحمد بن عبد الله بن مهران بن خانبه': 'محمد بن أحمد بن عبد الله بن مهران بن خانبه الكرخي',
    'محمد بن أحمد بن عبد الله أبو عبد الله البصري': 'محمد بن أحمد بن عبد الله البصري المفجع',
    'محمد بن أحمد بن محمد بن عبد الله بن إسماعيل': 'محمد بن أحمد بن محمد بن عبد الله الكاتب أبو بكر',
    'محمد بن أحمد بن محمد بن الحارث الخطيب بساوة أبو': 'محمد بن أحمد بن محمد بن الحارث الخطيب بساوة',
    # النجاشي وابن الغضائري يترجمون لنفس الرجل: أبو المفضل الشيباني
    'محمد بن عبد الله بن محمد بن عبيد الله بن': 'محمد بن عبد الله بن محمد الشيباني أبو المفضل',
    'محمد بن عبد الله بن محمد بن المطلب': 'محمد بن عبد الله بن محمد الشيباني أبو المفضل',
    'محمد بن عبيد الله بن أحمد بن محمد بن سليمان': 'محمد بن عبيد الله بن أحمد الزراري أبو طاهر',
}


def norm(s):
    s = DIAC.sub('', s)
    s = re.sub(r'[أإآٱ]', 'ا', s)
    s = s.replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي').replace('الرحمان', 'الرحمن')
    s = re.sub(r'[^ء-ي\s]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def head(text, n=HEAD_WORDS):
    return norm(text).split()[:n]


def name_part(text):
    """the man's name at the start of an entry: up to the first comma, full stop or «له»"""
    t = re.split(r'[،,.:؛(\[]|\s(?:له|روى|يكنى|ثقة|كان|من أصحاب|أخبرنا|عن)\s', text, maxsplit=1)[0]
    return re.sub(r'\s+', ' ', t).strip(' -')


def is_merged(page):
    c = collections.Counter(e['b'] for e in page['e'] if e['b'] in ONE)
    return any(k > 1 for k in c.values())


def plan(page):
    """[(name, [entry indexes])]: the first keeps the page; [] when there is nothing to split"""
    if page['name'] in SKIP:
        return []
    es = page['e']
    if page['name'] in MEN:
        men = [(nm, re.compile(rx)) for nm, rx in MEN[page['name']]]
        groups = [[] for _ in men]
        for i, e in enumerate(es):
            h = ' '.join(head(e['t'], MEN_HEAD))
            hit = [(m.start(), -j) for j, (_, rx) in enumerate(men) for m in [rx.search(h)] if m]
            groups[-min(hit)[1] if hit else 0].append(i)
        out = [(nm, g) for (nm, _), g in zip(men, groups)]
        return [out[0]] + [x for x in out[1:] if x[1]]
    if not is_merged(page):
        return []
    anchors = [i for i, e in enumerate(es) if e['b'] in ONE]
    toks = {i: set(head(name_part(es[i]['t']))) - STOP for i in anchors}
    common = set.intersection(*toks.values()) if toks else set()
    men = []  # [set of words, [anchor indexes]]
    for i in anchors:
        w = toks[i] - common
        if not w:
            continue
        for m in men:
            if w <= m[0] or m[0] <= w:
                m[0] |= w
                m[1].append(i)
                break
        else:
            men.append([set(w), [i]])
    if len(men) < 2:
        return []
    page_words = set(norm(page['name']).split()) - STOP - common
    main = max(range(len(men)), key=lambda k: (len(men[k][0] & page_words), -k))
    men.insert(0, men.pop(main))
    groups = [[] for _ in men]
    for i, e in enumerate(es):
        h = set(head(e['t'], 15))
        score = [len(m[0] & h) for m in men]
        best = max(score)
        k = score.index(best) if best and score.count(best) == 1 else 0
        groups[k].append(i)
    out = []
    for k, (w, anc) in enumerate(men):
        nm = page['name'] if k == 0 else tidy(name_part(es[anc[0]]['t']))
        nm = RENAME.get(nm, nm)
        if groups[k]:
            out.append((nm, groups[k]))
    return out if len(out) > 1 else []


def tidy(name):
    """a page name from the start of an entry, without the description that follows the name"""
    name = re.split(r'\s(?:وهو|شيخ|ثقة|ضعيف|عربي|جليل|ذكر|حاز|يلقب|من|كثير|كوفي|بغدادي|أصله|-)(?=\s|$)', name, maxsplit=1)[0]
    return ' '.join(name.strip(' -،').split()[:10])


def split_pages(narrators):
    """split every merged page in place; the new pages go at the end with new ids. Returns [(kept page, new pages)]"""
    done = []
    byname = {d['name']: d for d in narrators}
    for page in list(narrators):
        p = plan(page)
        if len(p) < 2:
            continue
        es = page['e']
        new = []
        for nm, idx in p[1:]:
            if nm in byname and byname[nm] is not page:
                # the other man already has his own page: his entries join it
                d = byname[nm]
                d['e'] = d['e'] + [es[i] for i in idx if es[i] not in d['e']]
            else:
                d = {'name': nm, 'v': '', 'vn': '', 'm': [], 'imams': [], 'teach': [], 'stud': [], 'r': [],
                     'e': [es[i] for i in idx], 'id': len(narrators)}
                narrators.append(d)
                byname[nm] = d
            new.append(d)
        page['e'] = [es[i] for i in p[0][1]]
        done.append((page, new))
    return done


def assemble(d, ns):
    """rulings, sect, teachers, students and Imams of one page from its entries, with build.py's rules (ns)"""
    import fixes, split
    rul, teach, stud, imams = [], [], [], []
    for x in d['e']:
        e = {'book': x['b'], 'text': x['t'], 'section': x['s'] or '', 'n': x['n'], 'name': d['name']}
        for r in ns['rulings_for'](e):
            r['b'] = x['b']
            rul.append(r)
        for (book, frag), (lab, kind) in ns['SECTION_VERDICT'].items():
            if x['b'] == book and frag in e['section']:
                rul.append({'t': lab, 'k': kind, 'b': book, 'c': '', 'w': '', 'sec': 1})
        t, s_, im = ns['links_for'](e)
        teach += t; stud += s_; imams += im
    rul = fixes.own_rulings(d['name'], split.own_rulings(d['name'], rul))
    d['v'], d['vn'] = fixes.own_verdict(d['name'], *ns['verdict_of'](rul))
    seen, uniq = set(), []
    for r in rul:
        if (r['t'], r['b']) not in seen:
            seen.add((r['t'], r['b']))
            uniq.append(r)
    d['r'] = uniq
    d['m'] = sorted({r['t'] for r in uniq if r['k'] == 'madhhab' and ns['sect_counts'](r)})
    dedup = lambda xs: list(dict.fromkeys(xs))
    d['imams'], d['teach'], d['stud'] = dedup(imams), dedup(teach)[:60], dedup(stud)[:80]
    order = list(ns['BOOK_INFO'])
    d['e'].sort(key=lambda x: (order.index(x['b']), x['n'] or 0))


def relink(narrators, changed, ns):
    """resolve the teacher and student names of the changed pages, and point other pages' links at the right man"""
    index = collections.defaultdict(set)
    for d in narrators:
        nn = ns['norm'](d['name'])
        ch, _ = ns['chain'](nn)
        for L in (2, 3, 4):
            if len(ch) >= L:
                index[' بن '.join(ch[:L])].add(d['id'])
        index[' '.join(nn.split()[:3])].add(d['id'])

    def resolve(n):
        ch, _ = ns['chain'](n)
        for L in (4, 3, 2):
            if len(ch) >= L:
                hit = index.get(' بن '.join(ch[:L]))
                if hit:
                    return next(iter(hit)) if len(hit) == 1 else None
        return None

    ids = {d['id'] for d in changed}
    for d in changed:
        d['teach'] = [[n, resolve(n)] for n in d['teach']]
        d['stud'] = [[n, resolve(n)] for n in d['stud']]
    for d in narrators:
        if d['id'] in ids:
            continue
        d['teach'] = [[n, resolve(ns['norm'](n)) if t in ids else t] for n, t in d['teach']]
        d['stud'] = [[n, resolve(ns['norm'](n)) if t in ids else t] for n, t in d['stud']]
    for d in narrators:
        for n, tid in d['teach']:
            if tid in ids and tid != d['id'] and all(x[1] != d['id'] for x in narrators[tid]['stud']):
                narrators[tid]['stud'].append([d['name'], d['id']])
        for n, sid in d['stud']:
            if sid in ids and sid != d['id'] and all(x[1] != d['id'] for x in narrators[sid]['teach']):
                narrators[sid]['teach'].append([d['name'], d['id']])


if __name__ == '__main__':
    path = Path(sys.argv[1])
    data = json.loads(path.read_text(encoding='utf-8'))
    if len(sys.argv) > 2 and sys.argv[2] == '--plan':
        for page in data['n']:
            p = plan(page)
            if len(p) > 1:
                print(f"== {page['id']} {page['name']}")
                for nm, idx in p:
                    print('   ', nm, '|', idx)
        sys.exit()
    sys.path.insert(0, str(Path(__file__).parent))
    import rerule, salam  # noqa: E402  (rerule loads build.py's rules into rerule.ns)
    ns = rerule.ns
    src = (Path(__file__).parent / 'build.py').read_text(encoding='utf-8')
    exec(src[src.index('# ---------- 4. teachers'):src.index('# ---------- 5. assemble')], ns)
    done = split_pages(data['n'])
    changed = {id(d): d for page, new in done for d in [page] + new}.values()
    for d in changed:
        assemble(d, ns)
    salam.apply(list(changed))
    relink(data['n'], list(changed), ns)
    for page, new in done:
        print(page['id'], page['name'], page['v'], len(page['e']), '|', ' | '.join(f"{d['id']} {d['name']} {d['v']} {len(d['e'])}" for d in new))
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
