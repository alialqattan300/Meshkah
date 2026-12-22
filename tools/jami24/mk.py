import json,re,html,zipfile,uuid,datetime,collections
J=json.load(open('blocks.json')); esc=lambda s:html.escape(re.sub(r'\( (\d+) \)','(\u00a0\\1\u00a0)',s),quote=False)  # no line break inside «( 30 )»
for b in J: b[2]=re.sub('عزّ?و جل','عزّ وجل',b[2])
title='جامع أحاديث الشيعة - الجزء الرابع والعشرون'; author='السيد البروجردي'
ch=[['تعريف الكتاب',['<h2 class="ttl">تعريف الكتاب</h2>']]]
pages=[]
for b in J:
    if not pages or pages[-1][0]!=b[0]: pages.append((b[0],[]))
    pages[-1][1].append(b)
assert len({p for p,_ in pages})==len(pages)==519,len(pages)
fnc=refc=0
for n,bl in pages:
    chunks=[[ch[-1],[]]]
    for _,k,t in bl:
        if k=='h':
            t=re.sub(r'^\( ?(\d+) ?\)',r'(\1)',t)
            if t=='تعريف الكتاب': continue
            # a section title with nothing under it but the next heading stays with that heading's chapter list
            ch.append([t,[f'<h2 class="ttl">{esc(t)}</h2>']]); chunks.append([ch[-1],[]])
        elif k=='p':
            if re.fullmatch(r'[* ]+',t): ch[-1][1].append('<p class="ttl">* * *</p>'); continue
            ch[-1][1].append(f'<p>{esc(t)}</p>'); chunks[-1][1]+=re.findall(r'\((\d+)\)',t)
    owe=[(c,r) for c,rs in chunks for r in rs]; refc+=len(owe)
    for t in [t for _,k,t in bl if k=='n']:
        m=re.match(r'\((\d+)\)',t); c=next((c for c,r in owe if m and r==m[1]),ch[-1]); c[1].append(f'<p class="fn">{esc(t)}</p>'); fnc+=1
    if n.isdigit(): ch[-1][1].append(f'<p class="pgno">[{n}]</p>')
print('chapters',len(ch),'pages',len(pages),'notes',fnc,'refs',refc)
T=esc(title); bid='urn:meshkah:jami_ahadith-24'
page=lambda t,b:f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="ar" xml:lang="ar" dir="rtl"><head><meta charset="UTF-8"/><title>{t}</title><link rel="stylesheet" href="style.css"/></head><body dir="rtl">{b}</body></html>'
src=zipfile.ZipFile('/home/claude/meshkah/data/classics/jami_ahadith/v023.epub'); css=src.read('OEBPS/style.css').decode()
man=[];sp=[];nav=[];ncx=[]
with zipfile.ZipFile('jami24.epub','w') as z:
    z.writestr(zipfile.ZipInfo('mimetype'),'application/epub+zip',compress_type=zipfile.ZIP_STORED)
    w=lambda p,s:z.writestr(p,s,compress_type=zipfile.ZIP_DEFLATED)
    w('META-INF/container.xml',src.read('META-INF/container.xml').decode())
    for i,(t,b) in enumerate(ch,1):
        t=esc(t); w(f'OEBPS/c{i}.xhtml',page(t,''.join(b)))
        man.append(f'<item id="c{i}" href="c{i}.xhtml" media-type="application/xhtml+xml"/>'); sp.append(f'<itemref idref="c{i}"/>'); nav.append(f'<li><a href="c{i}.xhtml">{t}</a></li>')
        ncx.append(f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{t}</text></navLabel><content src="c{i}.xhtml"/></navPoint>')
    w('OEBPS/style.css',css); w('OEBPS/nav.xhtml',page(T,f'<nav epub:type="toc" id="toc"><h1>{T}</h1><ol>{"".join(nav)}</ol></nav>'))
    w('OEBPS/toc.ncx',f'<?xml version="1.0" encoding="UTF-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="{bid}"/></head><docTitle><text>{T}</text></docTitle><navMap>{"".join(ncx)}</navMap></ncx>')
    w('OEBPS/content.opf',f'<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bid" xml:lang="ar" dir="rtl"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="bid">{bid}</dc:identifier><dc:title>{T}</dc:title><dc:creator>{author}</dc:creator><dc:language>ar</dc:language><meta property="dcterms:modified">2026-12-22T21:00:00Z</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="css" href="style.css" media-type="text/css"/>{"".join(man)}</manifest><spine toc="ncx" page-progression-direction="rtl">{"".join(sp)}</spine></package>')
