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
        if key != 'kashshi' and line.startswith('### $'):
            flush()
            head = clean(line.lstrip('#').lstrip().lstrip('$'))
            m = re.match(r'^[\s$-]*(\d+)\s*(?:[-/]\s*\d+)?\s*-?\s*(.*)$', head)
            n, rest = (int(m.group(1)), m.group(2)) if m else (None, head)
            cur = {'book': key, 'n': n, 'name': '', 'section': top, 'text': rest + ' '}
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


NEW_BOOKS = {'naqd', 'taraif', 'jami', 'idah', 'maalim'}
NAME_CUT = re.compile(r'(?:\s(?:عن|عنه|يروي|روى|روت|رويا|في|له|وله|يجئ|مر|ثقة|ضعيف|كوفي|قمي|من|وفي|الذي)\s|["\.:؛])')


def trim_name(n):
    n = NAME_CUT.split(' ' + n + ' ', maxsplit=1)[0].strip(' -،')
    return n or n


def main():
    allx = []
    custom = {'idah': parse_idah, 'maalim': parse_maalim, 'jami': parse_jami}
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
