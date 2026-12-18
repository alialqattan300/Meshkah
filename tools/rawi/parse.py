"""Parse OpenITI rijal texts into narrator entries for Meshkah's «راوي» page.

Output: entries.json, a list of {book, n, name, section, text}.
"""
import json, re, sys
from pathlib import Path

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else '/home/claude/rijal_src')
OUT = Path(__file__).with_name('entries.json')

BOOKS = {
    'najashi': 'najashi.txt',
    'tusi_rijal': 'tusi_rijal.txt',
    'tusi_fihrist': 'tusi_fihrist.txt',
    'kashshi': 'kashshi.txt',
    'ghadairi': 'ghadairi.txt',
    'khulasa': 'khulasa.txt',
    'ibndawud': 'ibndawud.txt',
    'naqd': 'naqd.txt',
    'taraif': 'taraif.txt',
    'jami': 'jami.txt',
    'idah': 'idah.txt',
    'maalim': 'maalim.txt',
    'muntajab': 'muntajab.txt',
    'tahrir': 'tahrir.txt',
    'damad': 'damad.txt',
    'amal': 'amal.txt',
    'tatmim': 'tatmim.txt',
    'takmila': 'takmila.txt',
    'darajat': 'darajat.txt',
    'iklil': 'iklil.txt',
    'wahid': 'wahid.txt',
    'khoei': 'khoei.txt',
}

NOISE = [
    (re.compile(r'PageV\d+P\d+'), ' '),
    (re.compile(r'NoteV\d+P\d+N\d+\s*-?'), ' '),
    (re.compile(r'\bms\d+\b'), ' '),
    (re.compile(r'أآلهتنا'), 'س'),          # OCR artefact in the Fihrist text
    (re.compile(r'\(\s*\d{1,3}\s*\)'), ' '),   # footnote calls (1)
    (re.compile(r'\[\s*\d*\s*\]'), ' '),        # [] and [12]
    (re.compile(r'(?<=[؀-ۿ،,.:])\s+\d{1,2}(?=\s|[،,.:]|$)'), ' '),  # bare footnote digits
    (re.compile(r'[ \t]+'), ' '),
]


def clean(s):
    for rx, rep in NOISE:
        s = rx.sub(rep, s)
    return s.strip()


def body_lines(path):
    text = path.read_text(encoding='utf-8')
    text = text.split('#META#Header#End#', 1)[-1]
    return text.splitlines()


def parse_book(key):
    lines = body_lines(SRC / BOOKS[key])
    entries, cur = [], None
    top = sub = ''

    def flush():
        if cur and cur['text'].strip():
            cur['text'] = clean(re.sub(r'\s+', ' ', cur['text']))
            entries.append(cur)

    for raw in lines:
        line = raw.rstrip()
        if not line.strip() or re.fullmatch(r'\s*PageV\d+P\d+\s*', line):
            continue
        m_head = re.match(r'^### (\|+)\s*(.*)$', line)
        if m_head:
            level, title = len(m_head.group(1)), clean(m_head.group(2))
            if key == 'damad' and level == 1 and re.search(r'(^|\s)(بن|ابن|أبو|أبي|ابى|ابو)\s', title):
                flush()
                name = re.sub(r'^في\s+', '', title)
                cur = {'book': key, 'n': len(entries) + 1, 'name': name, 'section': '', 'text': ''}
                continue
            if key == 'kashshi' and level == 1 and title:
                flush()
                name = re.sub(r'^(ما روي?|ما روى|في)\s+', '', title)
                name = re.sub(r'^(في)\s+', '', name)
                cur = {'book': key, 'n': len(entries) + 1, 'name': name, 'section': '', 'text': ''}
                continue
            if level == 1:
                top, sub = title, ''
            else:
                sub = title
            continue
        if key not in ('kashshi', 'damad') and line.startswith('### $'):
            flush()
            head = clean(line.lstrip('#').lstrip().lstrip('$'))
            m = re.match(r'^[\s$-]*\(?(\d+)\)?\s*(?:[-/]\s*\d+)?\s*-?\s*(.*)$', head)
            n, rest = (int(m.group(1)), m.group(2)) if m else (None, head)
            cur = {'book': key, 'n': n, 'name': '', 'section': top, 'text': rest + ' '}
            if key == 'darajat':
                md = re.match(r'^\s*\(([^)]{3,80})\)\s*(.*)$', rest)
                if md:
                    cur['name'] = md.group(1).strip()
                    cur['text'] = md.group(1) + ' ' + md.group(2) + ' '
            if key == 'ibndawud':
                cur['name'] = rest.strip()
                cur['text'] = ''
            continue
        if cur is None:
            continue
        t = line
        if t.startswith('~~'):
            t = t[2:]
        elif t.startswith('#'):
            t = t.lstrip('#')
        cur['text'] += t + ' '
    flush()
    return entries


def joined_text(key):
    out = []
    for raw in body_lines(SRC / BOOKS[key]):
        s = raw.strip()
        if not s or re.fullmatch(r'PageV\d+P\d+', s):
            continue
        if s.startswith('~~'):
            out.append(' ' + s[2:])
        else:
            out.append('\n' + s.lstrip('#').strip())
    return clean(re.sub(r'[ \t]+', ' ', ''.join(out)))


def parse_idah():
    ents, cur = [], None
    for raw in body_lines(SRC / BOOKS['idah']):
        s = raw.strip()
        m = re.match(r'^###\s*\|{2,}\s*\[(\d+)\]\s*(.*)$', s)
        if m:
            if cur: ents.append(cur)
            name = clean(m.group(2)).rstrip(':： ')
            cur = {'book': 'idah', 'n': int(m.group(1)), 'name': name, 'section': '', 'text': name + ': '}
            continue
        if cur is None or not s or s.startswith('###') or re.fullmatch(r'PageV\d+P\d+', s):
            continue
        cur['text'] += ' ' + s.lstrip('#~').strip()
    if cur: ents.append(cur)
    for e in ents: e['text'] = clean(re.sub(r'\s+', ' ', e['text']))
    return ents


def parse_maalim():
    t = joined_text('maalim').replace('\n', ' ')
    t = re.sub(r'\{فصل في:?[^}]*\}', ' ', t)
    parts = re.split(r'(?:(?<=\s)|^)(\d{1,4})\s*\{([^}]{1,60})\}', t)
    ents = []
    for i in range(1, len(parts) - 2, 3):
        n, nm, rest = int(parts[i]), parts[i + 1].strip(), parts[i + 2]
        text = clean(re.sub(r'\{([^}]*)\}', r'\1', nm + rest))
        name = re.split(r'[:،.]', text, maxsplit=1)[0].strip()
        ents.append({'book': 'maalim', 'n': n, 'name': name[:80], 'section': '', 'text': text})
    return ents


JAMI_MARK = re.compile(r'\((?:مح|س)\)')


def parse_jami():
    # A header line names a narrator and ends with the source mark (مح) or (س); the lines under it
    # list who narrated from him and where. Several short headers can share one line.
    lines = joined_text('jami').split('\n')
    ents, cur = [], None
    def is_header(seg):
        seg = seg.strip()
        if not seg or re.match(r'^(عنه|عن|وعنه|و?في\s*\[)', seg):
            return False
        before = seg.split(' في [')[0]
        first = re.split(r'[\[(،]', seg, maxsplit=1)[0].split()[:7]
        if 'عن' in first or 'عنه' in first:
            return False
        return bool(re.match(r'^[^\s]+ (?:بن|ابن|أبو|ابو)', seg)) and ' عنه ' not in ' ' + before[:40] + ' '
    for ln in lines:
        ln = ln.strip()
        if not ln:
            continue
        pieces = re.split(r'(?:(?<=\(مح\))|(?<=\(س\)))\s+', ln)
        for seg in pieces:
            if is_header(seg) and (JAMI_MARK.search(seg) or re.search(r'\[(?:جش|صه|ست|ق|قر|ظم|ضا|ين|ل|ي|كش|غض)[\].]', seg[:200])):
                if cur: ents.append(cur)
                name = re.split(r'[\[(،]', seg, maxsplit=1)[0].strip()
                cur = {'book': 'jami', 'n': len(ents) + 1, 'name': name[:80], 'section': '', 'text': seg}
            elif cur is not None:
                cur['text'] += ' ' + seg
    if cur: ents.append(cur)
    return ents


NEW_BOOKS = {'naqd', 'taraif', 'jami', 'idah', 'maalim', 'muntajab', 'tahrir', 'damad', 'amal', 'tatmim', 'takmila', 'darajat', 'iklil', 'wahid'}
NAME_CUT = re.compile(r'(?:\s(?:عن|عنه|يروي|روى|روت|رويا|في|له|وله|يجئ|مر|ثقة|ضعيف|كوفي|قمي|من|وفي|الذي)\s|["\.:؛])')


def trim_name(n):
    n = NAME_CUT.split(' ' + n + ' ', maxsplit=1)[0].strip(' -،')
    return n or n


def parse_tatmim():
    # entries are numbered lines "# (N) name ..."; footnotes also start "(N)", so keep only the running count
    ents, cur, last = [], None, 0
    for raw in body_lines(SRC / BOOKS['tatmim']):
        s = raw.strip()
        if not s or re.fullmatch(r'#?\s*PageV\d+P\d+', s):
            continue
        m = re.match(r'^#\s*\((\d+)\)\s*(.*)$', s)
        if m and (last == 0 or 0 < int(m.group(1)) - last <= 12) and not re.match(r'^[\d\s(]', m.group(2)):
            if cur: ents.append(cur)
            last = int(m.group(1))
            cur = {'book': 'tatmim', 'n': last, 'name': '', 'section': '', 'text': m.group(2) + ' '}
            continue
        if cur is not None and not s.startswith('###'):
            cur['text'] += s.lstrip('#~').strip() + ' '
    if cur: ents.append(cur)
    for e in ents: e['text'] = clean(re.sub(r'\s+', ' ', e['text']))
    return ents


WAHID_HEAD = re.compile(r'^#\s*(?:قوله\s+)?(?:في\s+)?((?:\S+\s+(?:بن|ابن)\s+\S+|(?:أبو|ابو|أبي|ابى|ابن)\s+\S+)[^:،.]{0,40})')


def parse_wahid():
    ents, cur, started = [], None, False
    for raw in body_lines(SRC / BOOKS['wahid']):
        s = raw.strip()
        if not s or re.fullmatch(r'#?\s*PageV\d+P\d+', s):
            continue
        if not started:
            # the introduction (the rules of rijal) runs until the first entry on «آدم» or «أبان»
            if re.match(r'^#\s*(?:قوله\s+)?(?:آدم|ادم|أبان|ابان|إبراهيم|ابراهيم)\s+بن', s):
                started = True
            else:
                continue
        m = WAHID_HEAD.match(s) if s.startswith('# ') else None
        if m:
            if cur: ents.append(cur)
            body = re.sub(r'^#\s*(?:قوله\s+)?(?:في\s+)?', '', s)
            cur = {'book': 'wahid', 'n': len(ents) + 1, 'name': '', 'section': '', 'text': body + ' '}
            continue
        if cur is not None and not s.startswith('###'):
            cur['text'] += s.lstrip('#~').strip() + ' '
    if cur: ents.append(cur)
    for e in ents: e['text'] = clean(re.sub(r'\s+', ' ', e['text']))
    return ents


def parse_khoei():
    """معجم رجال الحديث: «### $ 12 - name:» opens an entry, «### |» a chapter. Its numbers (رجال الشيخ (58)، الحديث 461)
    are references, so the text keeps them instead of going through clean()."""
    ents, cur, top = [], None, ''
    for raw in body_lines(SRC / BOOKS['khoei']):
        s = raw.strip()
        if not s or re.fullmatch(r'#?\s*~*\s*PageV\d+P\d+\s*', s):
            continue
        m = re.match(r'^###\s*\$\s*(\d+)\s*(?:ms\d+\s*)?-\s*(.*)$', s)
        if m and cur is not None and (m.group(2).lstrip().startswith('"') or (int(m.group(1)) < 30 and cur['n'] > 100)):
            # الكشي's narrations he quotes («### $ 3 - "حدثني…») and the numbered points of his argument belong to the entry
            cur['text'] += m.group(1) + ' - ' + m.group(2) + ' '
            continue
        if m:
            if cur: ents.append(cur)
            cur = {'book': 'khoei', 'n': int(m.group(1)), 'name': '', 'section': top, 'text': m.group(2) + ' '}
            continue
        mh = re.match(r'^###\s*\|\|\s*(\S.*)$', s)
        if mh:
            top = 'باب ' + mh.group(1).strip()  # «### || أب»: the names that begin with these letters
            continue
        if s.startswith('###'):
            if s.startswith('### $') and cur is not None:  # a line of the text tagged as a heading by mistake
                cur['text'] += s[5:].strip() + ' '
            continue
        if cur is not None:
            cur['text'] += s.lstrip('#~').strip() + ' '
    if cur: ents.append(cur)
    # a few headings lost their tag and run on inside the entry before them: «…ورعا. " 7846 - علي بن أبي حمزة: قال…»
    split = []
    for e in ents:
        while True:
            m = re.search(r'(?:^|\s)(%d)\s*-\s*([ء-ي][^:"]{2,60}):' % (e['n'] + 1), e['text'])
            if not m:
                break
            split.append(dict(e, text=e['text'][:m.start()]))
            e = dict(e, n=e['n'] + 1, text=e['text'][m.start(2):])
        split.append(e)
    ents = split
    for e in ents:
        t = re.sub(r'PageV\d+P\d+|NoteV\d+P\d+N\d+\s*-?|\bms\d+\b', ' ', e['text'])
        t = re.sub(r':section:\s*', '— ', t)
        e['text'] = re.sub(r'\s+', ' ', t).strip()
        e['name'] = re.sub(r'\([^)]*\)', ' ', re.split(r'[:.=]', e['text'], maxsplit=1)[0])
        e['name'] = re.sub(r'\s+', ' ', e['name']).strip()
        # «الحسن بن محمد بن يحيى: ابن داود الفحام أبو محمد: ثقة…»: the rest of his name, before his first word on him
        m = re.match(r'^[^:]{2,80}:\s*([^:.،,"=(]{2,50}):', e['text'])
        sfx = m.group(1).strip() if m else ''
        if sfx and not re.search(r'(?<![ء-ي])(?:قال|روى|روي|من|ذكره|عده|عنه|في|عن|له|وقع|تقدم|يأتي|يكنى|كان)(?![ء-ي])', sfx):
            e['full'] = e['name'] + ' ' + sfx
        else:
            e['full'] = e['name']
    return ents


def main():
    allx = []
    custom = {'idah': parse_idah, 'maalim': parse_maalim, 'jami': parse_jami, 'tatmim': parse_tatmim, 'wahid': parse_wahid, 'khoei': parse_khoei}
    for key in BOOKS:
        ents = custom[key]() if key in custom else parse_book(key)
        if key in NEW_BOOKS:
            for e in ents:
                e['name'] = trim_name(e['name'])
        print(key, len(ents))
        allx += ents
    OUT.write_text(json.dumps(allx, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
