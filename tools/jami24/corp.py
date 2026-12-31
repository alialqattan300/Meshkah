import zipfile,glob,re,html,json,collections,pickle,random
R='/home/claude/meshkah/data/'
W=re.compile('[ء-ي]+')
DIA=re.compile('[\u064b-\u0652\u0670\u0640]')
HZ=str.maketrans('أإآٱؤئ','اااا'+'وي')
def key(w): # loses hamza, ة/ه and ى/ي at the end
    w=w.translate(HZ); 
    return w[:-1]+{'ة':'ه','ى':'ي'}.get(w[-1],w[-1])
def docs():
    fs=sorted(glob.glob(R+'classics/jami_ahadith/*.epub'))
    for f in fs:
        z=zipfile.ZipFile(f); t=[]
        for n in z.namelist():
            if re.search(r'c\d+\.xhtml',n): t.append(html.unescape(re.sub('<[^>]+>',' ',re.sub('<head.*?</head>','',z.read(n).decode(),flags=re.S))))
        yield f,' '.join(t)
    for b in ('wasail','kafi','faqih','tahdhib','istibsar','minhaj_khoei','masalik'):
        for f in sorted(glob.glob(R+f'classics/{b}/*.json')): yield f,' '.join(json.load(open(f))['pages'])
    for f in sorted(glob.glob(R+'bihar/v0[3-9]*.json'))[:40]:
        try: yield f,' '.join(json.load(open(f))['pages'])
        except Exception as e: pass
def train(ds):
    U=collections.defaultdict(collections.Counter);L=collections.defaultdict(collections.Counter);Rr=collections.defaultdict(collections.Counter);B=collections.defaultdict(collections.Counter)
    for t in ds:
        w=W.findall(DIA.sub('',t)); k=[key(x) for x in w]
        for i,x in enumerate(w):
            if x[-1] in 'ةهىي' and len(x)>1:
                e=x[-1]; a=k[i-1] if i else ''; c=k[i+1] if i+1<len(k) else ''
                U[k[i]][e]+=1; L[a,k[i]][e]+=1; Rr[k[i],c][e]+=1; B[a,k[i],c][e]+=1
    return U,L,Rr,B
def pick(M,a,k,c):
    U,L,Rr,B=M
    if k not in U: return None,0
    u=U[k]; n=sum(u.values()); s={}
    for e in u:
        p=u[e]/n
        def sm(C,p,m): t=sum(C.values()); return (C[e]+m*p)/(t+m)
        pl=sm(L.get((a,k),{}) or collections.Counter(),p,3); pr=sm(Rr.get((k,c),{}) or collections.Counter(),p,3)
        q=pl*pr/max(p,1e-6)
        b=B.get((a,k,c)); 
        s[e]=(q,(b[e] if b else 0),sum(b.values()) if b else 0)
    Z=sum(v[0] for v in s.values()) or 1
    s={e:(b+2*q/Z)/(t+2) for e,(q,b,t) in s.items()}
    e=max(s,key=s.get); return e,s[e]
if __name__=='__main__':
    D=list(docs()); print(len(D),sum(len(t) for _,t in D)//10**6,'M chars')
    held=[t for f,t in D if 'jami_ahadith/v023' in f]
    M=train(t for f,t in D if 'jami_ahadith/v023' not in f)
    w=W.findall(DIA.sub('',held[0])); k=[key(x) for x in w]; tot=bad=unk=0; er=collections.Counter()
    for i,x in enumerate(w):
        if x[-1] in 'ةهىي' and len(x)>1:
            tot+=1; e,p=pick(M,k[i-1] if i else '',k[i],k[i+1] if i+1<len(k) else '')
            if e is None: unk+=1
            elif e!=x[-1]: bad+=1; er[x,e]+=1
    print('held-out',tot,'wrong',bad,'unknown',unk); print(er.most_common(40))
    M=train(t for f,t in D); pickle.dump([dict(m) for m in M],open('m.pkl','wb'))
