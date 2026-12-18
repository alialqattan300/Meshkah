"""Build data/hadith/chapters.json: every chapter (باب) of the seven hadith books with the hadiths in it.

    python3 tools/hadith/chapters.py

{book: [[volume, first hadith i, last hadith i, title], …]}. The topic search matches a topic with
these titles. الكافي، الفقيه، التهذيب والاستبصار carry the title in each hadith ("bab"); in الوسائل،
المستدرك والبحار it is read from the "## … باب …" headings of the library pages, because a hadith there
is a span of those pages ("a": [first page, offset, last page, offset]).

data/hadith/topics.json is written by hand: {topic: {"t": [chapter-title words], "p": [phrases in the
hadith text, without tashkeel or hamza; a trailing * takes any ending]}}.
"""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / 'data'
D = '[0-9٠-٩]'
# where the chapter's verses or first hadith start, when they share the heading's line
END = re.compile(rf'(?:الآيات|الآية|الأخبار)\s*:|\sالآيات\s|\s\(?{D}+\)?\s*-\s|\({D}{{2,}}\)|\sأقول\s*:|\sأقول قد|\[\s*{D}+\s*\]|\s{D}+\s+{D}+\s|\sقال الشيخ\s')


def tidy(t):
    t = re.sub(r'[*"«»()\[\]#|]+', ' ', t)
    t = re.sub(rf'^[\s\d٠-٩\-–ـ.،:]*', '', t)
    t = re.sub(rf'^(?:{D}+\s*)?باب\s*{D}*\s*', 'باب ', t)
    return re.sub(r'\s+', ' ', t).strip(' -–،:.')[:220].strip()


def page_chapters(pages):
    """[(page, offset, title)] of the chapter headings."""
    out = []
    for k, p in enumerate(pages):
        off = 0
        lines = p.split('\n')
        for j, l in enumerate(lines):
            if l.startswith('## ') and re.search(r'(?:^|[\s(*])باب(?:[\s)*]|$)', l[:60]):
                body = l[3:]
                m = END.search(body, 25 if len(body) > 25 else 0)
                t = tidy(body[:m.start()] if m else body)
                if len(t) < 12 and j + 1 < len(lines):  # "(باب)" alone: its title is on the next line
                    nx = lines[j + 1].lstrip('# ')
                    m = END.search(nx)
                    t = tidy(t + ' ' + (nx[:m.start()] if m else nx[:200]))
                if len(t) >= 6:
                    out.append((k, off, t))
            off += len(l) + 1
    return out


idx = json.loads((ROOT / 'hadith/index.json').read_text(encoding='utf-8'))['books']
res = {}
for b, meta in idx.items():
    rows = res[b] = []
    for v in sorted(map(int, meta['vols'])):
        h = json.loads((ROOT / f'hadith/{b}/v{v:02d}.json').read_text(encoding='utf-8'))['h']
        heads = []
        if meta.get('pages'):
            path = ROOT.parent / meta['pages'].replace('{v:03d}', f'{v:03d}').lstrip('/')
            heads = page_chapters(json.loads(path.read_text(encoding='utf-8'))['pages'])
        j, cur = 0, ''
        for x in h:
            if heads:
                while j < len(heads) and heads[j][:2] <= (x['a'][0], x['a'][1]):
                    cur = heads[j][2]; j += 1
                t = cur
            else:
                t = x.get('bab') or ''
                m = END.search(t, 8) if len(t) > 8 else None
                t = tidy(t[:m.start()] if m else t)
            if not t:
                continue
            if rows and rows[-1][0] == v and rows[-1][3] == t and rows[-1][2] < x['i']:
                rows[-1][2] = x['i']
            else:
                rows.append([v, x['i'], x['i'], t])
    n = sum(r[2] - r[1] + 1 for r in rows)
    print(b, len(rows), 'chapters', n, 'hadiths')
(ROOT / 'hadith/chapters.json').write_text(json.dumps(res, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
