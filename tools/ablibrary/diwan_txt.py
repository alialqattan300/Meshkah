"""Turn saved ablibrary (any book; prose lines written as "a * b" become verses) articleBody HTML into per-page txt files in tools/diwans/RULES.md format.
Usage: python3 -I diwan_txt.py <raw_dir> <book_id> <out_dir>"""
import sys, os, re, html, glob
raw, book, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
TOK = re.compile(r'<h1[^>]*>(.*?)</h1>|<span class="text-center block whitespace-pre-line">(.*?)</span>|<span data-abl-content="footnote"[^>]*>(.*?)</span></span>|<(?:span|p) class="(?:mb-2 )?select-text whitespace-pre-line ?">(.*?)</(?:span|p)>', re.S)
strip = lambda s: html.unescape(re.sub(r'<[^>]+>', '', s))
def verse(l):
    l = l.strip()
    if not l: return None
    if l.replace(' ', '') in ('***', '**'): return '|| * * *'
    parts = [p.strip() for p in re.split(r'\s\*\s', l)]
    if len(parts) >= 2 and all(parts): return ' ||| '.join(parts)
    return '|| ' + l
stats = {'pages': 0, 'unknown': 0}
for f in sorted(glob.glob(os.path.join(raw, f'{book}-*.html'))):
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
            for l in strip(fnote).splitlines():
                if l.strip(): lines.append('^^ ' + l.strip())
        elif prose is not None:
            infn = fn_part > 0 and m.start() > fn_part
            for l in strip(prose).splitlines():
                l = l.strip()
                if not l: continue
                if infn: lines.append('^^ ' + l)
                elif l.replace(' ', '') == '***': lines.append('|| * * *')
                elif re.search(r'\S\s\*\s\S', l) and len(re.split(r'\s\*\s', l)) == 2: lines.append(verse(l))
                else: lines.append(l)
    # check nothing in the page was missed: all visible text must be covered
    body_txt = ' '.join(strip(re.sub(r'<span class="text-xs text-accent-text/70">هامش</span>', '', h).replace('itemProp="articleBody">', '')).split())
    got = ' '.join(' '.join(re.sub(r'^(@@ \d+|## |\|\| |\^\^ )', '', x) for x in lines[1:]).replace(' ||| ', ' * ').split())
    if len(got) < 0.97 * len(body_txt):
        stats['unknown'] += 1; print('short page', p, len(got), len(body_txt))
    if len(lines) == 1: lines.append('%% blank')
    open(os.path.join(out, f'{p:03d}.txt'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    stats['pages'] += 1
print(book, stats)
