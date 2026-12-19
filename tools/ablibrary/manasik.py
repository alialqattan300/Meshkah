"""Turn Firecrawl job-status dumps of ablibrary.net book 2997 (مناسك الحج للشيخ وحيد الخراساني) into a
Meshkah volume: one paragraph per line, headings start with "## ", numbered issues each on their own line.
Usage: python3 -I manasik.py out.json dump1.json [dump2.json ...]"""
import json, re, sys

pages = {}
for f in sys.argv[2:]:
    for o in json.load(open(f))['ops']:
        if o.get('status') != 'completed' or not o.get('data'):
            continue
        m = re.search(r'/b/2997/(\d+)', o['target'])
        pages[int(m.group(1))] = o['data']['markdown']

ARD = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
ITEM = re.compile(r'^(\d+\s*-\s|\(\s*\d+\s*\)\s*-|الأول\s*:|الثاني\s*:|الثالث\s*:|الرابع\s*:|الخامس\s*:|السادس\s*:|السابع\s*:|الثامن\s*:|التاسع\s*:|العاشر\s*:|الشرط\s|الأمر\s|الفصل\s|فصل\s|المقصد\s|الباب\s|الواجب\s|الأولى\s*:|الثانية\s*:|الثالثة\s*:|الرابعة\s*:|الخامسة\s*:)')
END = re.compile(r'[.:،,؛)\]»]$')


def body(md, n):
    md = md.replace('\\[', '[').replace('\\]', ']').replace('\\-', '-').replace('\\*', '*')
    lines = md.splitlines()
    # drop the site header: everything up to the "صN" line
    k = next((i for i, l in enumerate(lines) if re.fullmatch(r'ص\s*[٠-٩0-9]+', l.strip())), None)
    if k is None:
        raise SystemExit(f'page {n}: no header')
    lines = [l.strip() for l in lines[k + 1:]]
    return [l for l in lines if l]


def headlike(l):
    w = l.lstrip('# ').split()
    if not w or l[0] in '"«(ف' or w[0] in ('اللهم', 'قد', 'من', 'إلى', 'على', 'في'):
        return False
    return not any(t.startswith('و') and t not in ('وجوب', 'وجوه') for t in w)


def split_tails(lines):
    """A heading glued to the end of the previous paragraph ("... إشكال . شرائط وجوب حجة الاسلام")
    gets its own line when the next printed line starts a new item."""
    res = []
    for i, l in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        m = re.match(r'^(.*[.:])\s+([^.:،]+)$', l)
        if m and nxt and ITEM.match(nxt) and len(m.group(2).split()) <= 5 and not ITEM.match(m.group(2)) and headlike(m.group(2)):
            res += [m.group(1), '\x00' + m.group(2).strip()]
        else:
            res.append(l)
    return res


def paragraphs(lines, at_start):
    """Join printed lines into paragraphs; a heading is a short line standing alone."""
    lines = split_tails(lines)
    out, cur = [], ''
    for i, l in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ''
        prev_end = (not cur) or bool(re.search(r'[.:]$', cur.strip()))
        words = l.split()
        if l.startswith('\x00'):
            if cur:
                out.append(cur)
            out.append('## ' + l[1:])
            cur = ''
            continue
        if prev_end and len(words) <= 6 and not END.search(l) and (not nxt or ITEM.match(nxt) or len(nxt.split()) > 6) and not ITEM.match(l) and headlike(l) and (at_start or cur):
            if cur:
                out.append(cur)
            out.append('## ' + l.lstrip('# '))
            cur = ''
            continue
        cur = (cur + ' ' + l).strip() if cur else l
        at_start = False
    if cur:
        out.append(cur)
    # ablibrary glued paragraphs together: split before numbered issues "12 - " after a full stop
    res = []
    for p in out:
        if p.startswith('## '):
            res.append(p)
            continue
        parts = re.split(r'(?<=[.:])\s+(?=\d{1,3}\s-\s|الشرط\s+(?:الأول|الثاني|الثالث|الرابع|الخامس)|(?:الأول|الثاني|الثالث|الرابع|الخامس|السادس|السابع|الثامن|التاسع|العاشر)\s*:)', p)
        res.extend(x.strip() for x in parts if x.strip())
    return [re.sub(r'\s+', ' ', p).replace(' .', '.').replace(' ،', '،').replace(' :', ':') for p in res]


def renumber_split(page_paras):
    """The source lost the full stop before some issues ("... الأصل 71 - من مات"): walk the issues
    in order and start a paragraph at the next expected number wherever it sits."""
    last = 0
    out = []
    for paras in page_paras:
        res = []
        for p in paras:
            m = re.match(r'^(\d{1,3}) - ', p)
            if m and 0 < int(m.group(1)) - last <= 3:
                last = int(m.group(1))
            while not p.startswith('## '):
                m = re.search(r'(?<=[^(\d\s])\s(%d) - ' % (last + 1), p)
                if not m:
                    break
                res.append(p[:m.start()].strip())
                p = p[m.start():].strip()
                last += 1
            res.append(p)
        out.append([x for x in res if x])
    return out


pno, page_paras = [], []
for n in sorted(pages):
    ls = body(pages[n], n)
    if not ls:
        continue
    page_paras.append(paragraphs(ls, True))
    pno.append(n)
texts = ['\n'.join(p) for p in renumber_split(page_paras)]

missing = [n for n in range(1, 381) if n not in pages]
vol = {'vol': 1, 'title': 'مناسك الحج - الشيخ وحيد الخراساني', 'pno': pno, 'pages': texts}
json.dump(vol, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
print('pages fetched', len(pages), 'with text', len(pno), 'missing', missing[:20], len(missing))
