"""Build an EPUB from per-page transcription files (format in RULES.md).

Usage: python3 build_epub.py <txt_dir> <out.epub> "<title>" "<author>"
Text is copied as written; only XML escaping is applied. Chapters start at
each `##` heading; the printed page number is kept as a small marker.
"""
import sys, os, re, uuid, zipfile, html, datetime

txt_dir, out, title, author = sys.argv[1:5]
esc = lambda s: html.escape(s.replace('⟦?⟧', ''), quote=False)

pages = sorted(f for f in os.listdir(txt_dir) if re.fullmatch(r'\d{3}\.txt', f))
chapters = [{'title': title, 'body': []}]
fns = []

def flush_fns(ch):
    for f in fns:
        ch['body'].append(f'<p class="fn">{esc(f)}</p>')
    fns.clear()

for name in pages:
    lines = open(os.path.join(txt_dir, name), encoding='utf-8').read().splitlines()
    pg = None
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith('@@'):
            pg = s[2:].strip()
            continue
        if s.startswith('%%'):
            continue  # notes about blank or image-only pages
        if s.startswith('^^'):
            fns.append(s[2:].strip())
            continue
        if s.startswith('## '):
            flush_fns(chapters[-1])
            h = s[3:].strip()
            chapters.append({'title': h, 'body': [f'<h2 class="ttl">{esc(h)}</h2>']})
            continue
        ch = chapters[-1]
        if s.startswith('### '):  # subheading inside a chapter
            ch['body'].append(f'<h3 class="ttl">{esc(s[4:].strip())}</h3>')
            continue
        if '|||' in s:
            parts = [x.strip() for x in s.split('|||')]
            a, b = parts[0], parts[1]
            ch['body'].append(f'<div class="bayt"><span class="sadr">{esc(a)}</span> <span class="ajz">{esc(b)}</span></div>')
            for extra in parts[2:]:  # a refrain printed as a third column
                ch['body'].append(f'<p class="ttl">{esc(extra)}</p>')
        elif s.startswith('||'):
            ch['body'].append(f'<p class="ttl">{esc(s[2:].strip())}</p>')
        else:
            ch['body'].append(f'<p>{esc(s)}</p>')
    flush_fns(chapters[-1])
    if pg and pg != '-':
        chapters[-1]['body'].append(f'<p class="pgno">[{esc(pg)}]</p>')

chapters = [c for c in chapters if c['body']]
T = esc(title)
page = lambda t, body: ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n'
    '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ar" xml:lang="ar" dir="rtl">'
    f'<head><meta charset="UTF-8"/><title>{t}</title><link rel="stylesheet" href="style.css"/></head><body dir="rtl">{body}</body></html>')
css = ('body{text-align:right;line-height:1.9;margin:0 5%}p{margin:0 0 .8em}h1,h2,h3{line-height:1.4}'
       '.pgno{text-align:center;font-size:.8em;color:#888;font-weight:400}.ttl{text-align:center}'
       '.bayt{margin:0 0 .35em;overflow:hidden}.bayt .sadr{display:block;text-align:right}'
       '.bayt .ajz{display:block;text-align:left;padding-right:2em}.fn{font-size:.85em;color:#555}')
bid = 'urn:meshkah:' + uuid.uuid4().hex
man, spine, nav, ncx = [], [], [], []
with zipfile.ZipFile(out, 'w') as z:
    z.writestr(zipfile.ZipInfo('mimetype'), 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
    def w(p, s): z.writestr(p, s, compress_type=zipfile.ZIP_DEFLATED)
    w('META-INF/container.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
    for i, c in enumerate(chapters, 1):
        f, ct = f'c{i}.xhtml', esc(c['title'])
        w('OEBPS/' + f, page(ct, ''.join(c['body'])))
        man.append(f'<item id="c{i}" href="{f}" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="c{i}"/>')
        nav.append(f'<li><a href="{f}">{ct}</a></li>')
        ncx.append(f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{ct}</text></navLabel><content src="{f}"/></navPoint>')
    w('OEBPS/style.css', css)
    w('OEBPS/nav.xhtml', page(T, f'<nav epub:type="toc" id="toc"><h1>{T}</h1><ol>{"".join(nav)}</ol></nav>'))
    w('OEBPS/toc.ncx', f'<?xml version="1.0" encoding="UTF-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{bid}"/></head><docTitle><text>{T}</text></docTitle><navMap>{"".join(ncx)}</navMap></ncx>')
    mod = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')
    w('OEBPS/content.opf', f'<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bid" xml:lang="ar" dir="rtl"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bid">{bid}</dc:identifier><dc:title>{T}</dc:title><dc:creator>{esc(author)}</dc:creator><dc:language>ar</dc:language><meta property="dcterms:modified">{mod}</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="css" href="style.css" media-type="text/css"/>{"".join(man)}</manifest><spine toc="ncx" page-progression-direction="rtl">{"".join(spine)}</spine></package>')
print(out, 'chapters', len(chapters), 'pages', len(pages))
