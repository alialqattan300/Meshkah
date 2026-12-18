"""alhawzaonline Fawaid al-Usul chapter files -> pages [(pno, text)]"""
import re, html, glob, collections, json, sys
AR = r'\u0621-\u064A'
def blocks(h):
    h = h[h.find('id="table2"'):]
    h = re.sub(r'(?is)<script.*?</script>', '', h)
    h = re.sub(r'(?i)<br\s*/?>', '\n', h)
    out = []
    for m in re.finditer(r'(?is)<(p|h[1-6])\b[^>]*>(.*?)(?=<(?:p|h[1-6])\b|</td>)', h):
        tag, body = m.group(1).lower(), m.group(2)
        t = html.unescape(re.sub(r'<[^>]+>', '', body)).replace('\u200d', '').replace('\xa0', ' ')
        ls = [re.sub(r'[ \t]+', ' ', l).strip() for l in t.split('\n')]
        ls = [l for l in ls if l]
        if ls: out.append((tag, ls))
    return out
def load(vol):
    allb = []
    for f in sorted(glob.glob(f'fw/{vol}_*.html')):
        allb += blocks(open(f).read())
    return allb
def fix_wraps(ls, freq):
    """join wrapped lines; the source drops a final alif at many wraps (لا->ل, أيضا->أيض)"""
    out = ''
    for i, l in enumerate(ls):
        if i:
            m = re.search(f'([{AR}]+)$', out)
            if m:
                w = m.group(1)
                if freq[w + 'ا'] > 3 * max(freq[w], 1) and not l.startswith('ا'):
                    out += 'ا'
            out += ' '
        out += l
    return out
PAGE = re.compile(r'^ص\s*(\d+)$')
def pages(vol):
    bl = load(vol)
    text = '\n'.join(l for _, ls in bl for l in ls)
    freq = collections.Counter(re.findall(f'[{AR}]+', text))
    res, cur, pno, fn = [], [], None, False
    def close():
        if pno is not None and cur: res.append([pno, cur[:]])
    for tag, ls in bl:
        if len(ls) == 1 and PAGE.match(ls[0]):
            close(); pno = int(PAGE.match(ls[0]).group(1)); cur.clear(); fn = False; continue
        # a page marker may sit at the start of a block
        while ls and PAGE.match(ls[0]):
            close(); pno = int(PAGE.match(ls[0]).group(1)); cur.clear(); fn = False; ls = ls[1:]
        if not ls: continue
        if ls[0] == '(هامش)':
            if not fn: cur.append('----------'); fn = True
            ls = ls[1:]
            if not ls: continue
        t = fix_wraps(ls, freq)
        t = re.sub(r'\s*\[\*\]\s*$', '', t).strip()
        if not t: continue
        if tag.startswith('h') and not fn: t = '## ' + t
        cur.append(t)
    close()
    return res
if __name__ == '__main__':
    ps = pages(sys.argv[1])
    n = [p for p, _ in ps]
    print(len(ps), n[:5], n[-5:], [(n[i-1], n[i]) for i in range(1, len(n)) if n[i] != n[i-1] + 1][:20])
