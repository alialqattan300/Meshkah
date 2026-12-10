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
            m = re.match(r'^[\s$-]*(\d+)\s*(?:-\s*\d+)?\s*-?\s*(.*)$', head)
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


def main():
    allx = []
    for key in BOOKS:
        ents = parse_book(key)
        print(key, len(ents))
        allx += ents
    OUT.write_text(json.dumps(allx, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
