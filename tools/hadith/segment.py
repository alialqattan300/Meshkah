"""Split the four books (OpenITI) into hadiths.
Output hadiths.json: list of {id, b(book), v(vol), p(page), n(number used in citation), k(kitab), bab, t(text)}.
A PageVxxPyyy marker closes page yyy of volume xx, so a hadith's page is the first marker after its start."""
import json, re, sys
from pathlib import Path

SRC = Path(__file__).parent / 'src'
sys.path.insert(0, '/home/claude/meshkah/tools/bihar')
from clean import clean_page  # noqa: E402  (OpenITI markup cleaner used for library books)

PAGE = re.compile(r'PageV(\d+)P(\d+)')
START = {
    'kafi': re.compile(r'^# (\d+)\s*[-ـ–]\s*(.*)$'),
    'faqih': re.compile(r'^# (?:\d\s+)?(\d{1,4})\s*-?\s*(?=\D)(.*)$'),
    'tahdhib': re.compile(r'^### \$\s*(?:\((\d+)\))?\s*\*?\s*(?:\d+\s*-?)?\s*(.*)$'),
    'istibsar': re.compile(r'^### \$\s*(?:\d+\s*-\s*)?(.*)$'),
}


TUSI = re.compile(r'^(?:فالوجه|والوجه|فأما|وأما|فلا ينافي|فلا تنافي|فلا ينافيان|فهذا|فهذه|فهذان|فالمعنى|قال محمد بن الحسن|قال الشيخ|ويدل|والذي يدل|والذي|ولأن|لأن|فما تضمن|والأخبار|والمراد|فيحتمل|ويحتمل|فإنه يحتمل|ولا ينافي|فالخبر|والخبر|فليس|وليس في|وهذا|وهذه|ألا ترى|فيكون|ويكون|يدل على|فإن قيل|قيل له|وإنما|فإنما|على أنه|مع أنه|والوجه فيه|ولو سلم|والذي أعتمده|والذي نقوله|فأول ما)')


def lines(book):
    t = (SRC / f'{book}.txt').read_text(encoding='utf-8')
    t = t.split('#META#Header#End#', 1)[1]
    return t.split('\n')


def tidy(s):
    s = re.sub(r'\bms\d+\b|PageV\d+P\d+', ' ', s)
    s = re.sub(r'\(\d{1,2}\)', ' ', s)  # footnote marks
    s = re.sub(r'^\s*\*?\s*\d+\s*-\s*', '', s)
    s = s.replace('~~', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s


def segment(book):
    out, cur, kitab, bab = [], None, '', ''
    count = {}  # running number per volume (Istibsar, and Tahdhib lines with no number)
    pending = []  # hadiths waiting for their page marker
    vol_now = 1
    rx = START[book]
    lastn = 0
    after_page = False
    src = lines(book)
    if book in ('tahdhib', 'istibsar'):
        # «… السواد * (87) * 38 - فأما ما رواه …»: a hadith starting inside a line, and chapter titles run into the text
        split = []
        for raw in src:
            parts = re.split(r'\s(?=\*?\s*\(\d{1,4}\)\s*\*?\s*\d{1,3}\s*-\s)', raw)
            split.append(parts[0])
            split += ['### $ ' + x.lstrip('* ') for x in parts[1:]]
        src = split
    if book == 'kafi':
        # a hadith can start mid-line after the end of the previous one: «… وعرج.  3 - أحمد بن إدريس، عن …»
        LEAD = r'(?:محمد|علي|أحمد|احمد|عدة|الحسين|الحسن|حميد|وبهذا|وبإسناده|وعنه|عنه|سهل|ابن|أبو|أبي|جماعة|وعن|عن|إبراهيم|يونس|سعد|داود|الفضل|القاسم|جعفر|معلى|بعض|غير|عبد|حمدويه|أخبرنا|حدثني|حدثنا|روي|وروي|العدة|محمد|موسى|عيسى|عمر|هارون|أبان)'
        split = []
        for raw in src:
            parts = re.split(r'(?:\s|^~~)(?=\d{1,3}\s*[-ـ–]\s*' + LEAD + r'\b)', raw)
            split.append(parts[0])
            split += ['# ' + x for x in parts[1:]]
        src = split
    if book == 'faqih':
        # Saduq numbers run through each volume; a number can also start mid-line ("… (1) 418 - وسأل …"),
        # so split there, but only for the number that comes next
        joined = []
        for raw in src:  # a paragraph is one line, so a number at a line end meets its text on the next line
            if raw.startswith('~~') and joined and 'PageV' not in raw and 'PageV' not in joined[-1]:
                joined[-1] = joined[-1].rstrip() + ' ' + raw[2:].strip()
            else:
                joined.append(raw)
        split, last = [], 0
        for raw in joined:
            m0 = re.match(r'^# (?:\d\s+)?(\d{1,4})\s*-?\s*(?=\D)', raw)
            if m0 and (last == 0 or 0 < int(m0.group(1)) - last <= 25):
                last = int(m0.group(1))
            cuts = []
            for m in re.finditer(r'\s(\d{1,4})\s*-\s*(?=["“]?\s*[\u0621-\u064a])', raw):
                n = int(m.group(1))
                if 0 < n - last <= 3:
                    cuts.append(m.start()); last = n
            prev = 0
            for c in cuts:
                split.append(raw[prev:c] if prev == 0 else '# ' + raw[prev:c].strip())
                prev = c
            split.append(raw if prev == 0 else '# ' + raw[prev:].strip())
        src = split
    for raw in src:
        line = raw.rstrip()
        if PAGE.fullmatch(line.strip().lstrip('# ').strip()):
            after_page = True
        for m in PAGE.finditer(line):
            v, p = int(m.group(1)), int(m.group(2))
            vol_now = v
            for h in pending:
                h['v'], h['p'] = v, p
            pending = []
        if line.startswith('### |'):
            lvl = len(re.match(r'^### (\|+)', line).group(1))
            title = tidy(re.sub(r'^### \|+\s*', '', line))
            title = re.sub(r'^\d+\s*', '', title)
            title = re.sub(r'^\(?باب\)?\s*\*?\s*', 'باب ', title)
            title = re.sub(r'[*()]', ' ', title)
            title = re.sub(r'\s+', ' ', title).strip()
            if lvl == 1:
                kitab, bab = title, ''
            else:
                bab = title
            if cur:
                out.append(cur); cur = None
            continue
        m = rx.match(line)
        if m and book == 'faqih':
            n = int(m.group(1))
            if lastn and not (0 < n - lastn <= 25):
                m = None
            else:
                lastn = n
        if m:
            if cur:
                out.append(cur)
            if book == 'istibsar':
                num, body = None, m.group(1)
            else:
                num, body = m.group(1), m.group(2)
            cur = {'b': book, 'v': vol_now, 'p': 0, 'n': int(num) if num else None, 'k': kitab, 'bab': bab, 't': body}
            pending.append(cur)
            continue
        if cur is None:
            continue
        # in Faqih, Tahdhib and Istibsar a new unnumbered paragraph is the author speaking, not the hadith
        # (a "# " line right after a page marker only continues the paragraph cut by the page)
        if book != 'kafi' and line.startswith('# ') and not PAGE.fullmatch(line[2:].strip()) and not after_page:
            body = line[2:].strip()
            # Tusi starts his own words with «فالوجه، فأما، ويدل…»; Saduq speaks once the hadith's quotation is closed
            if (book in ('tahdhib', 'istibsar') and TUSI.match(body)) or (book == 'faqih' and cur['t'].count('"') % 2 == 0):
                out.append(cur); cur = None
                continue
        if line.strip() and not PAGE.fullmatch(line.strip().lstrip('# ').strip()):
            after_page = False
        if line.startswith('#') and not line.startswith('# ') and not line.startswith('~~'):
            continue
        s = line[2:] if line.startswith('# ') else line
        if PAGE.fullmatch(s.strip()) or not s.strip():
            continue
        cur['t'] += ' ' + s
    if cur:
        out.append(cur)
    res = []
    for h in out:
        h['t'] = tidy(h['t'])
        if len(h['t']) < 15:
            continue
        key = (h['b'], h['v'])
        count[key] = count.get(key, 0) + 1
        if h['n'] is None:
            h['n'] = count[key]
        h['i'] = count[key]  # position in the volume, unique
        h['id'] = f"{h['b']}-{h['v']}-{h['i']}"
        res.append(h)
    return res


if __name__ == '__main__':
    allh = []
    for b in ('kafi', 'faqih', 'tahdhib', 'istibsar'):
        hs = segment(b)
        vols = sorted({h['v'] for h in hs})
        print(b, len(hs), 'vols', vols[:3], '…', vols[-1], 'no page:', sum(1 for h in hs if not h['p']))
        allh += hs
    json.dump(allh, open(Path(__file__).parent / 'hadiths.json', 'w'), ensure_ascii=False)
