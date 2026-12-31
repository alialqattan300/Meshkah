"""Turn saved ablibrary articleBody HTML of a PROSE book into per-page txt files (tools/diwans/RULES.md format).
ablibrary keeps the printed line breaks of scanned prose, so lines are joined back into paragraphs:
a line much shorter than a full printed line ends a paragraph. Short standalone lines become `### ` subheadings,
and standalone lines matching --chapter REGEX become `## ` chapters (EPUB table of contents).
Usage: python3 -I prose_txt.py <raw_dir> <book_id> <out_dir> [chapter_regex]"""
import sys, os, re, html, glob
raw, book, out = sys.argv[1:4]
CH = re.compile(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] else None
os.makedirs(out, exist_ok=True)
TOK = re.compile(r'<h1[^>]*>(.*?)</h1>|<span class="text-center block whitespace-pre-line">(.*?)</span>|<span data-abl-content="footnote"[^>]*>(.*?)</span></span>|<(?:span|p) class="(?:mb-2 )?select-text whitespace-pre-line ?">(.*?)</(?:span|p)>', re.S)
strip = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s))
files = sorted(glob.glob(os.path.join(raw, f'{book}-*.html')))
# full printed line length of this book
lens = sorted(len(l.strip()) for f in files for m in TOK.finditer(open(f, encoding='utf-8').read()) if m.group(4)
              for l in strip(m.group(4)).splitlines() if l.strip())
FULL = lens[int(len(lens) * .8)] if lens else 60
END = tuple('.:؟?!»"\')]')
def verse(l):
    l = l.strip()
    if not l: return None
    if l.replace(' ', '') in ('***', '**', '*'): return '|| * * *'
    parts = [p.strip() for p in re.split(r'\s\*\s', l)]
    if len(parts) >= 2 and all(parts): return ' ||| '.join(parts)
    return '|| ' + l
SPEECH = ('قال', 'وقال', 'فقال', 'أقول', 'وأقول', 'فأقول', 'قلت', 'فقلت', 'وقلت', 'قالوا', 'وقالوا', 'فأجاب', 'وأجاب')
def is_sub(l, nxt):
    """A standalone short line that reads as a subheading."""
    if len(re.findall(r'[\u0621-\u064A]', l)) < 3 or l[0] in '،,.؛:!؟?)»':
        return False
    if re.fullmatch(r'\[[^\[\]]{3,90}\]', l):  # editor's topic heading in square brackets
        return True
    if nxt is None or len(nxt) <= len(l) or len(l) > FULL * .5 or len(l.split()) > 8:
        return False
    if l.endswith(('،', ',', '-', '.', '؛', '!', '؟', '?')):
        return False
    if l.endswith(':') and l.split()[0] in SPEECH and len(l.split()) <= 4:
        return False
    return True
def paras(text, fn=False):
    """Join printed lines into paragraphs; yield output lines."""
    raw_lines = [l.strip() for l in text.splitlines()]
    res, cur, prev_end = [], [], True
    for i, l in enumerate(raw_lines):
        if not l:
            if cur: res.append(' '.join(cur)); cur = []
            prev_end = True; continue
        nxt = next((x for x in raw_lines[i + 1:] if x), None)
        vp = re.split(r'\s\*\s', l)
        if not fn and len(vp) == 2 and all(1 < len(x.strip()) <= 60 for x in vp) and not l.startswith('*'):
            if cur: res.append(' '.join(cur)); cur = []
            res.append(' ||| '.join(x.strip() for x in vp)); prev_end = True; continue
        if not fn and prev_end and not cur:
            if CH and re.fullmatch(r'\(\s*[\d٠-٩]+\s*\)', l) and nxt is not None and CH.match(nxt):
                raw_lines[i + 1 + raw_lines[i + 1:].index(nxt)] = l + ' ' + nxt  # section number joins its title
                continue
            if CH and CH.match(l):
                if len(l) <= FULL * .6:
                    res.append('## ' + l); prev_end = True; continue
                w = l.split()  # a long line opens a paragraph: its first words name the chapter, the text stays whole
                res.append('## ' + ' '.join(w[:8]) + (' …' if len(w) > 8 else ''))
            if is_sub(l, nxt):
                res.append('### ' + l); prev_end = True; continue
        if fn and re.match(r'^(\(?[\d٠-٩]+\)?|\[\s*[\d٠-٩]+\s*\])\s*[-–]?\s', l) and cur:
            res.append(' '.join(cur)); cur = []
        cur.append(l)
        prev_end = (l.endswith(END) and len(l) < FULL * .92) or (len(l) < FULL * .45 and not l.endswith(('،', ',', '-')))
        if prev_end:
            res.append(' '.join(cur)); cur = []
    if cur: res.append(' '.join(cur))
    return res
stats = {'pages': 0, 'short': 0, 'ch': 0, 'sub': 0}
for f in files:
    p = int(re.search(r'-(\d+)\.html$', f).group(1))
    h = open(f, encoding='utf-8').read()
    lines = [f'@@ {p}']
    fn_part = h.find('data-abl-content="footnote" class="px-3')
    for m in TOK.finditer(h):
        hd, vs, fnote, prose = m.groups()
        if hd is not None:
            t = ' '.join(strip(hd).split())
            if t: lines.append('## ' + t)
        elif vs is not None:
            for l in strip(vs).splitlines():
                v = verse(l)
                if v: lines.append(v)
        elif fnote is not None:
            lines += ['^^ ' + x for x in paras(strip(fnote), fn=True)]
        else:
            infn = fn_part > 0 and m.start() > fn_part
            for x in paras(strip(prose), fn=infn):
                if infn: lines.append('^^ ' + x)
                elif x.replace(' ', '') == '***': lines.append('|| * * *')
                else: lines.append(x)
    body_txt = ' '.join(strip(re.sub(r'<span class="text-xs text-accent-text/70">هامش</span>', '', h).replace('itemProp="articleBody">', '')).split())
    got = ' '.join(' '.join(re.sub(r'^(@@ \d+|### |## |\|\| |\^\^ )', '', x) for x in lines[1:]).replace(' ||| ', ' * ').split())
    if len(got) < 0.97 * len(body_txt):
        stats['short'] += 1; print('short page', p, len(got), len(body_txt))
    stats['ch'] += sum(x.startswith('## ') for x in lines); stats['sub'] += sum(x.startswith('### ') for x in lines)
    if len(lines) == 1: lines.append('%% blank')
    open(os.path.join(out, f'{p:03d}.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    stats['pages'] += 1
if stats['ch'] < 5 and stats['sub']:  # too few chapters for a table of contents: subheadings become chapters
    for f in glob.glob(os.path.join(out, '*.txt')):
        t = open(f, encoding='utf-8').read()
        open(f, 'w', encoding='utf-8').write(re.sub(r'(?m)^### ', '## ', t))
    stats['promoted'] = True
print(book, 'full line', FULL, stats)
