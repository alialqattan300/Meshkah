"""Split the corrected text of معجم رجال الحديث into entries.

Usage: python3 parse.py <corrected file from fix.py> <out entries.json>
Each entry: {"n", "name", "vol", "page", "text" (paragraphs joined by \\n)}
al-Khoei's opinion of each man is not picked out of his text (he argues it across pages): see mufid.py.
"""
import json, re, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
body = src.read_text(encoding='utf-8').split('#META#Header#End#', 1)[1]

NAME_STOP = re.compile(r'\s(?=(?:قال|وقال|روى|عده|وعده|ذكره|تقدم|يأتي)\s)')
MARKS = re.compile(r'~:section:|<[^>]*>|\bms\d+\b|PageV\w+')


def paragraphs(raw):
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
        cur = s.lstrip('#').strip()
    if cur:
        lines.append(cur)
    out = []
    for l in lines:
        l = re.sub(r'\s+', ' ', MARKS.sub(' ', l)).strip()
        if l and not l.startswith('|'):
            out.append(l)
    return out


# page of every heading: a PageVxxPyyy mark closes page yyy of volume xx
marks = [(m.start(), int(m.group(1)), int(m.group(2))) for m in re.finditer(r'PageV(\d+)P(\d+)', body)]
heads = list(re.finditer(r'^### \$ (\d+) - (.*)$', body, flags=re.M))
entries, mi = [], 0
for k, h in enumerate(heads):
    end = heads[k + 1].start() if k + 1 < len(heads) else len(body)
    while mi < len(marks) and marks[mi][0] < h.start():
        mi += 1
    vol, page = (marks[mi][1], marks[mi][2]) if mi < len(marks) else (24, 0)
    paras = paragraphs(body[h.end():end])
    after = None
    head = re.sub(r'\s+', ' ', MARKS.sub(' ', h.group(2))).strip()
    # «سليمان بن عبد الرحمان الهمداني: تقدم في سلمان.», «سلام بن عبد الله قال النجاشي: (…»: text on the heading line
    cut = NAME_STOP.search(head)
    c = head.find(':')
    if cut and (c < 0 or cut.start() < c):
        name, after = head[:cut.start()], head[cut.start():]
    elif c >= 0:
        name, after = head[:c], head[c + 1:]
    else:
        name, after = head, ''
    name = name.strip()
    hd = name
    # «السري بن عبد الله:» + «ابن الحارث بن العباس …: من أصحاب السجاد»: the name runs on in the first line
    if paras and not (after and after.strip()):
        m = re.match(r'^((?:\(?[\u0621-\u064A]+\)?\s*){1,10}?):\s*(.*)$', paras[0])
        if m and re.match(r'^\(?(?:ابن|بن|بنت|ال|أبو|أبي|مولى)', m.group(1)) and not re.search(
                r'(?<![\u0621-\u064A])(?:قال|روى|عده|ذكره|من أصحاب|عنه|في)(?![\u0621-\u064A])', m.group(1)):
            name = name + ' ' + m.group(1).strip()
            paras[0] = m.group(2)
            if not paras[0]:
                paras.pop(0)
    if after and after.strip():
        paras.insert(0, after.strip())
    entries.append({'n': int(h.group(1)), 'name': name, 'hd': hd, 'vol': vol, 'page': page, 'text': '\n'.join(paras)})

out.write_text(json.dumps(entries, ensure_ascii=False), encoding='utf-8')
print(len(entries), 'entries')
