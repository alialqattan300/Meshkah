"""Split وسائل الشيعة، مستدرك الوسائل and بحار الأنوار into hadiths, straight from the library copies
(data/classics/wasail, data/classics/mustadrak, data/bihar), so a hadith is kept as a span of those pages
instead of a second copy of its text. Output hadiths2.json: {id, b, v, p, n, i, u, a:[page0, off0, page1, off1], k, bab, t}."""
import json, re, glob, bisect
from pathlib import Path

ROOT = Path('/home/claude/meshkah/data')
DIG = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
# a hadith starts «(5845) 9 - …» or «5329 / 14 - …» (global number, number in the chapter) or «9 - …» at a line start
GEN = re.compile(r'\((?P<g>\d+)\)\s*(?P<l>\d+)\s*-\s|(?<![\d/])(?P<g2>\d{1,5})\s*/\s*(?P<l2>\d{1,4})\s*-?\s(?=\D)|(?:^|\n)\s*(?P<g3>\d{3,5})\s+(?P<l4>\d{1,4})\s*-?\s(?=\D)|(?:^|\n)\s*(?P<l3>\d{1,4})\s*-\s(?!باب)')
BOOKS = {
    'wasail': (ROOT / 'classics/wasail', GEN),
    'mustadrak': (ROOT / 'classics/mustadrak', GEN),
    'bihar': (ROOT / 'bihar', re.compile(r'(?:^|\n)\s*(?P<l3>\d{1,3})\s*-\s(?!باب)')),
}
# where the compiler starts speaking or a new chapter begins: the hadith ends there
END = {
    'wasail': re.compile(r'\n\s*أقول\s*:|(?<=\s)\d+\s*-\s*باب\s|\n##\s'),
    'mustadrak': re.compile(r'\n\s*(?:قلت|أقول)\s*:|(?<=\s)\d+\s*-\s*\(?\s*باب\s|\n##\s|\n\s*\[?\s*\d+\s*\]?\s*-?\s*\(?باب'),
    'bihar': re.compile(r'\n\s*(?:بيان|أقول|توضيح|إيضاح|تبيين|تذنيب|تحقيق|تنبيه|فائدة|أقول وبالله)\s*:?|\n##\s|\n\s*\d+\s*-\s*باب'),
}
BAB = re.compile(r'(?:^|\n|\s)(\d+)\s*-\s*(باب[^\n(]{3,160})')


def volumes(book):
    d, _ = BOOKS[book]
    for f in sorted(glob.glob(str(d / 'v*.json'))):
        yield json.load(open(f))


def segment(book):
    rx, end = BOOKS[book][1], END[book]
    out = []
    for vol in volumes(book):
        v = vol['vol']
        pages = vol['pages']
        starts, buf, pos = [], [], 0
        for t in pages:
            starts.append(pos)
            buf.append(t)
            pos += len(t) + 1
        full = '\n'.join(buf).translate(DIG)

        def at(off):
            k = bisect.bisect_right(starts, off) - 1
            return k, off - starts[k]
        babs = [(m.start(), re.sub(r'\s+', ' ', m.group(2)).strip()) for m in BAB.finditer(full)]
        bpos = [b[0] for b in babs]
        ms = list(rx.finditer(full))
        count = 0
        for j, m in enumerate(ms):
            gd0 = m.groupdict()
            s = m.start('l3') if gd0.get('l3') else m.start('g3') if gd0.get('g3') else m.start()
            nxt = ms[j + 1].start() if j + 1 < len(ms) else len(full)
            e2 = end.search(full, m.end(), nxt)
            e = e2.start() if e2 else nxt
            text = full[s:e].strip()
            if len(text) < 20:
                continue
            body = re.sub(r'\s+', ' ', full[m.end():e]).strip()
            count += 1
            p0, o0 = at(s)
            p1, o1 = at(e)
            k = bisect.bisect_right(bpos, s) - 1
            gd = m.groupdict()
            n = int(gd.get('g') or gd.get('g2') or gd.get('g3') or gd.get('l3'))
            out.append({'b': book, 'v': v, 'i': count, 'id': f'{book}-{v}-{count}', 'n': n,
                        'p': vol['pno'][p0], 'u': p0, 'a': [p0, o0, p1, o1], 'k': '', 'bab': babs[k][1][:160] if k >= 0 else '',
                        't': body})
    return out


if __name__ == '__main__':
    allh = []
    for b in BOOKS:
        hs = segment(b)
        print(b, len(hs), 'vols', len({h['v'] for h in hs}))
        allh += hs
    json.dump(allh, open(Path(__file__).parent / 'hadiths2.json', 'w'), ensure_ascii=False)
