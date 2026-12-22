import pymupdf,re,unicodedata,json,collections
d=pymupdf.open('j.pdf')
MARK=set('\u064b\u064c\u064d\u064e\u064f\u0650\u0651\u0652\u0670')
CM={'\ufc5e':'\u0651\u064c','\ufc5f':'\u0651\u064d','\ufc60':'\u0651\u064e','\ufc61':'\u0651\u064f','\ufc62':'\u0651\u0650','\ufc63':'\u0651\u0670'}
MARK|=set(CM)
MIR=str.maketrans('()[]{}«»<>',')(][}{»«><')
def nf(c):
    if c=='ﷲ': return 'لله'
    return unicodedata.normalize('NFKC',c)
odd=collections.Counter()
def page(i):
    r=d[i].get_text('rawdict'); rows=[]
    for b in r['blocks']:
        if b['type']: continue
        for l in b['lines']:
            for s in l['spans']:
                for c in s['chars']:
                    rows.append((round(c['origin'][1],1),c['origin'][0],c['bbox'][2],c['c'],s['color'],s['font'],s['size']))
    rows.sort(key=lambda t:t[0]); lines=[]
    for c in rows:
        if lines and abs(lines[-1][0]-c[0])<8: lines[-1][1].append(c)
        else: lines.append([c[0],[c]])
    out=[]
    for y,cs in lines:
        base=[c for c in cs if c[3] not in MARK]; mk=[c for c in cs if c[3] in MARK]
        base.sort(key=lambda c:-(c[1]+c[2])/2)
        att=collections.defaultdict(list)
        for m in mk:
            cand=[(abs((b[1] if m[3] in CM else b[2])-m[1]),k) for k,b in enumerate(base) if b[3]!=' ']
            if not cand: continue
            e,k=min(cand); 
            if e>1.5: odd[round(e)]+=1
            att[k]+=list(CM.get(m[3],m[3]))
        toks=[]
        for k,b in enumerate(base):
            t=nf(b[3])
            if b[3] in '()[]{}«»<>': t=t.translate(MIR)
            ms=''.join(sorted(att[k],key=lambda x:x!='\u0651'))
            toks.append((t+ms,b[4],b[5]))
        s=''.join('\ue000'+t if (c==0xee and t.strip()) else t for t,c,_ in toks)
        s=re.sub(r'\d[\d/.,:]*\d',lambda m:m[0][::-1],s)
        s=re.sub(r'\ue000\(((?:\ue000\d)+)\ue000\)',lambda m:'⟦'+m[1].replace('\ue000','')[::-1]+'⟧',s).replace('\ue000','')
        s=re.sub(r'[A-Za-z][A-Za-z.@ ]*[A-Za-z]',lambda m:m[0][::-1],s)
        s=re.sub(' +',' ',s.replace('ـ','')).strip()
        if not s: continue
        col=collections.Counter((c,f) for t,c,f in toks if t.strip()).most_common(1)[0][0]
        x0=min(b[1] for b in base if b[3]!=' '); out.append((y,s,col[0],col[1],x0))
    return out
if __name__=='__main__':
    P=[page(i) for i in range(len(d))]
    json.dump(P,open('raw.json','w'),ensure_ascii=False)
    print('odd',odd)
    print(collections.Counter((hex(l[2]),l[3]) for p in P for l in p))
    print(collections.Counter(round(b[0]-a[0]) for p in P for a,b in zip(p,p[1:])).most_common(25))
    for i in (15,17,300): print('\n==',i+1); [print(l[0],round(l[4]),l[3][:6],l[1]) for l in P[i]]
