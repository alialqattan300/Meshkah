"""Split an OpenITI book (بحار الأنوار by default) into one JSON file per volume for Meshkah.

Source: github.com/OpenITI/1125AH data/1111Majlisi/1111Majlisi.BiharAnwar/
        1111Majlisi.BiharAnwar.Shia001432Vols-ara1  (Beirut, 2nd corrected ed., 1403/1983)
Usage:  python3 split.py <source file> <output dir> [book name] [book key]
        The book key (e.g. wasail) is the folder name in data/classics; books in clean.BAB_BOOKS
        get their "12 - باب ..." lines as headings, and books in
        clean.MAJLIS_BOOKS their "المجلس ..." lines.
Output: v001.json … : {"vol", "title", "pno": [page numbers], "pages": [page text]}
Page text uses Meshkah's page format: one paragraph per line, headings start with "## ".
In OpenITI a PageVxxPyyy marker closes page yyy of volume xx.
"""
import json, re, sys
from pathlib import Path

from clean import BAB_BOOKS, MAJLIS_BOOKS, clean_page

src, out = Path(sys.argv[1]), Path(sys.argv[2])
NAME = sys.argv[3] if len(sys.argv) > 3 else 'بحار الأنوار'
FIND_TOPIC = NAME == 'بحار الأنوار'
KEY = sys.argv[4] if len(sys.argv) > 4 else out.name
BAB, MAJLIS = KEY in BAB_BOOKS, KEY in MAJLIS_BOOKS
out.mkdir(parents=True, exist_ok=True)
text = src.read_text(encoding='utf-8').split('#META#Header#End#', 1)[1]

ONES = ['', 'الأول', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع', 'العاشر']
UNITS = ['', 'الحادي', 'الثاني', 'الثالث', 'الرابع', 'الخامس', 'السادس', 'السابع', 'الثامن', 'التاسع']
TENS = {2: 'العشرون', 3: 'الثلاثون', 4: 'الأربعون', 5: 'الخمسون', 6: 'الستون', 7: 'السبعون', 8: 'الثمانون', 9: 'التسعون'}


def ordinal(n):
    if n >= 100:
        rest = n - 100
        return 'المئة' if not rest else ordinal(rest) + ' بعد المئة'
    if n <= 10:
        return ONES[n]
    if n < 20:
        return UNITS[n - 10] + ' عشر'
    t, u = divmod(n, 10)
    return TENS[t] if not u else UNITS[u] + ' و' + TENS[t]


def page_text(raw):
    raw = re.sub(r'\bms\d+\b', ' ', raw)
    lines, cur = [], ''
    for ln in raw.splitlines():
        s = ln.strip()
        if not s:
            continue
        if s.startswith('~~'):
            cur += ' ' + s[2:].strip()
            continue
        if cur:
            lines.append(cur)
        m = re.match(r'^###\s*\|+\s*(.*)$', s)
        if m:
            cur = ('## ' + m.group(1).strip()) if m.group(1).strip() else ''
        else:
            cur = s.lstrip('#').strip()
    if cur:
        lines.append(cur)
    text = '\n'.join(re.sub(r'\s+', ' ', l).strip() for l in lines if l.strip() and l.strip() != '##')
    return clean_page(text, BAB, MAJLIS)


vols = {}
pos = 0
for m in re.finditer(r'PageV(\d+)P(\d+)', text):
    v, p = int(m.group(1)), int(m.group(2))
    body = page_text(text[pos:m.start()])
    pos = m.end()
    vols.setdefault(v, []).append((p, body))

if set(vols) == {0}:  # a one-volume book is numbered V00 in OpenITI
    vols = {1: vols[0]}
for v, pages in sorted(vols.items()):
    # the same page number can close twice (a split page): join them
    merged = {}
    for p, b in pages:
        merged[p] = (merged[p] + '\n' + b).strip() if p in merged else b
    pnos = sorted(merged)
    topic = ''
    for p in pnos[:40]:
        h = re.search(r'^## \*?\s*\(?\s*(كتاب [^\n()*:]{2,40})', merged[p], re.M)
        if h:
            topic = h.group(1).strip(' :*')
            break
    if not FIND_TOPIC:
        topic = ''
    title = (f'{NAME} - الجزء {ordinal(v)}' if len(vols) > 1 else NAME) + (f' - {topic}' if topic else '')
    data = {'vol': v, 'title': title, 'pno': pnos, 'pages': [merged[p] for p in pnos]}
    (out / f'v{v:03d}.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(v, len(pnos), title)
