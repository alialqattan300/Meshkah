"""Turn a Turath al-Anbiya / ShiaOnlineLibrary text PDF into a Meshkah classics volume.
usage: pdf2vol.py in.pdf out.json vol "title" """
import sys, re, json, unicodedata
import pypdf
BIDI = dict.fromkeys(map(ord, '\u200e\u200f\u202a\u202b\u202c\u202d\u202e\ufeff\u00ad'), None)
SWAP = str.maketrans('()[]{}', ')(][}{')
AD = '٠١٢٣٤٥٦٧٨٩'
def ar2int(s): return int(''.join(str(AD.index(c)) if c in AD else c for c in s))
PNO = re.compile(r'^\(\s*([0-9٠-٩]+)\s*\)$')
SEP = re.compile(r'^\s*-{5,}\s*(.*)$')
END = '.:؟!»"*'
def clean(t):
    t = unicodedata.normalize('NFKC', t).translate(BIDI).translate(SWAP)
    # pypdf writes every digit run of this RTL text backwards (١٣٥٥ -> ٥٥٣١)
    t = re.sub(r'[0-9٠-٩]+', lambda m: m.group(0)[::-1], t)
    return t
def paras(lines):
    """join wrapped lines into paragraphs"""
    if not lines: return []
    w = max(len(l) for l in lines)
    out = []
    for l in lines:
        if out and not out[-1].endswith(tuple(END)) and not re.match(r'^(\(\s*[0-9٠-٩]+\s*\)|[0-9٠-٩]+\s*-)', l):
            out[-1] += ' ' + l
        elif out and out[-1].endswith(tuple(END)) and len(out[-1].split('\n')[-1]) >= 0.8 * w and not re.match(r'^(\(\s*[0-9٠-٩]+\s*\)|[0-9٠-٩]+\s*-)', l):
            # full-width line ending in punctuation: sentence ended mid-paragraph
            out[-1] += ' ' + l
        else:
            out.append(l)
    return out
PNO2 = re.compile(r'^\(?\s*([0-9٠-٩]+)\s*\)?$')
def lines_of(raw):
    ls = [re.sub(r'\s+', ' ', l).strip() for l in clean(raw).split('\n')]
    return [l for l in ls if l]
def build(body, fn):
    if not fn and len(body) <= 2 and sum(map(len, body)) < 60:
        return '\n'.join('## ' + l for l in body)   # a section title page (كتاب المكاسب، قاعدة نفي الضرر…)
    text = '\n'.join(paras(body))
    if fn:
        notes = []
        for l in fn:
            if notes and not re.match(r'^(\(\s*[0-9٠-٩]+\s*\)|[0-9٠-٩]+\s*-)', l): notes[-1] += ' ' + l
            else: notes.append(l)
        text += '\n----------\n' + '\n'.join(notes)
    return text.strip()
def main(src, dst, vol, title):
    r = pypdf.PdfReader(src)
    pages = []          # [pno, body, fn]
    body, fn, infn, last = [], [], False, 0
    def close(pno):
        nonlocal body, fn, infn
        if pages and pages[-1][0] == pno:     # one printed page split over two PDF pages
            pages[-1][1] += body; pages[-1][2] += fn
        elif body or fn:
            pages.append([pno, body, fn])
        body, fn, infn = [], [], False
    for i, pg in enumerate(r.pages):
        if i == 0: continue  # library metadata card
        ls = lines_of(pg.extract_text() or '')
        pno = None
        if ls and PNO2.match(ls[-1]) and (ls[-1].startswith('(') or ls[-1].endswith(')')):
            pno = ar2int(PNO2.match(ls[-1]).group(1)); ls = ls[:-1]
        for l in ls:
            m = SEP.match(l)
            if m and not infn:
                infn = True
                if m.group(1): fn.append(m.group(1))
                continue
            (fn if infn else body).append(l)
        if pno is not None:
            close(pno); last = pno
    if body or fn: close(last + 1)
    pages = [(n, build(b, f)) for n, b, f in pages]
    pages = [(n, t) for n, t in pages if t]
    json.dump({'vol': int(vol), 'title': title, 'pno': [n for n, _ in pages], 'pages': [t for _, t in pages]},
              open(dst, 'w', encoding='utf-8'), ensure_ascii=False)
    print(dst, len(pages), 'pages')
if __name__ == '__main__': main(*sys.argv[1:5])
