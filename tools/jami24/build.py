import json,re,pickle,collections,os,sys
from corp import key,pick
P=json.load(open('raw.json')); M=pickle.load(open('m.pkl','rb')); V,K=pickle.load(open('v.pkl','rb'))
D='\u064b-\u0652\u0670'; A='ء-ي'
TOK=re.compile(f'[{A}][{A}{D}]*'); bare=lambda s:re.sub(f'[{D}]','',s)
log=collections.Counter();unk=collections.Counter();low=collections.Counter();spl=collections.Counter()
YA=set('في وفي كافي ابي وابي لابي بابي يعني بني عني اني فاني لكني ولكني المعزي توفي لعلي يصلي ياتي وياتي تاتي عمي رضي المروي يدري ينبغي اثني واثني ولي وبني لقي النعمي الذي التي هي حتي'.split())-{'حتي'}
MA=set('حتي تعالي الي والي صلي وصلي اكتفي'.split())
HA=set('كره'.split())
PRE=['أبو','ابو','أبا','ابا','أبي','ابي','وأبو','وأبي','لأبي','فأبو','ما','لا','عبد','عبيد','لعبد','وعبد','أمير','عند','الحمد','بحمد','فيحمد','حمد','يحمد','فليحمد','فاحمد','عز','يا','ان','إن','انشاء','بعد','ولي','لا','ولا','فلا','رسول','بيت','هبة']
def split(tok):
    b=bare(tok)
    if len(b)<5 : return tok
    for p in PRE:
        r=b[len(p):]
        if not b.startswith(p) or len(r)<2: continue
        nk=K.get(key(b),0); rk=K.get(key(r),0)
        if r in('كم','هما','ميه','لي','لهما','هم','ها','ه','نا'): continue
        if p=='عز' and r!='وجل': continue
        if p in('ما','لا','ولا','فلا','ان','إن','بعد','ولي','عند','يا','حمد') and nk>=3: continue
        if p in('ان','إن') and not r.startswith('شاء'): continue
        if (r in('الله','لله') and p not in('ما','لا','ان','إن','يا','ولا','فلا')) or r=='وجل' or (r.startswith('ال') and rk>=20) or (rk>=150 and nk<30):
            if nk>rk and r!='الله' : continue
            n=0;j=0
            while n<len(p) or (j<len(tok) and re.match(f'[{D}]',tok[j])):
                n+=not re.match(f'[{D}]',tok[j]); j+=1
            spl[p+' '+r]+=1; return tok[:j]+' '+tok[j:]
    return tok
def pre(s):
    s=s.replace('ی','ي').replace('ک','ك').replace('ۀ','ة').replace('ہ','ه')
    s=re.sub(r'(⟧|\)|»)(?=['+A+r'])',r'\1 ',s); s=re.sub(r'(?<=['+A+D+r'])(⟦|\(|«)',r' \1',s)
    s=re.sub(r'(\d)-(?=\s|$)',r'\1 -',s); s=re.sub(r'\s-(?=['+A+r'\d])',' - ',s); s=re.sub(r'(?<=['+A+D+r'])- ',' - ',s)
    s=TOK.sub(lambda m:split(m[0]),s)
    s=re.sub(f'(?<![{A}{D}])و[ ]+(?=[{A}])','و',s)     # «و آله» -> «وآله»
    s=re.sub(r'(?<!⟦)\((\d+)\)',r'( \1 )',s)
    return re.sub(' +',' ',s).strip()
def restore(L):
    T=[(i,m.start(),m.end(),m[0]) for i,s in enumerate(L) for m in TOK.finditer(s)]
    B=[bare(t[3]) for t in T]; k=[key(b) for b in B]; out=[[] for _ in L]; pos=[0]*len(L)
    for i,(li,a,z,w) in enumerate(T):
        b=B[i]
        if len(b)>1 and b[-1] in 'هىي':
            prv=k[i-1] if i else ''; nx=k[i+1] if i+1<len(k) else ''
            e,p=pick(M,prv,k[i],nx); x=k[i]
            if b.endswith('لله'): e='ه';p=1
            elif b[-1]!='ه' and re.search('[ىي]\u0651[\u064b-\u0650]*$',w): e='ي';p=1
            elif x in('روي','وروي') and nx in('ان','انه','انهم','لو','اطيلوا'): e='ي';p=1
            elif x=='سقي' and nx=='الخمر': e='ي';p=1
            elif x=='الحسني' and nx=='قال': e='ي';p=1
            elif b in('مسئله','خائره','أبوجحيفه','جحيفه','وجوزينه'): e='ة';p=1
            elif x in YA and not(x=='ابي' and nx in('ان','الله')): e='ي';p=1
            elif x in MA: e='ى';p=1
            elif b[-1]!='ه' and re.search('[ىي]\u0651[\u064b-\u0650]*$',w): e='ي';p=1
            elif x in('وكثيره','كثيره') and (nx=='حرام' or prv.endswith('قليله')): e='ه';p=1
            elif b[-1]=='ه' and re.search('(صلوه|الزكوه|الحيوه)$',b): e='ة';p=1
            if e is None:
                unk[b]+=1; e=b[-1]
                if e=='ه' and re.match('^(ال|وال|بال|فال|لل|كال)',b): e='ة'
                if e=='ى': e='ي'
            elif p<.72: low[' '.join(B[max(0,i-1):i])+' ['+b[:-1]+e+'] '+' '.join(B[i+1:i+2])]+=1
            j=max(q for q,c in enumerate(w) if c in 'هىي'); w=w[:j]+e+w[j+1:]; log[b[:-1]+e]+=1
        out[li].append(L[li][pos[li]:a]+w); pos[li]=z
    return [''.join(o)+l[q:] for o,l,q in zip(out,L,pos)]
# 1) blocks: (printed page, kind, text)
Bk=[]; 
def paras(ls,notes=False):
    r=[];py=None
    for y,s,col,font,x in ls:
        h='h' if font=='BTitrBold' else 'p'
        new=py is None or h!=r[-1][0] or (re.match(r'\d+ ?-',s) if notes else y-py>30)
        if new and h=='h' and r and r[-1][0]=='h' and y-py<33: new=False
        if new: r.append([h,s,col])
        else: r[-1][1]+=' '+s
        py=y
    return r
ismark=lambda s:re.match('ص ?:',s)
for i in range(13,16):
    ls=[l for l in P[i] if not ismark(l[1])]
    if i==13: # title page: the lines of pdf p.13 after «هوالمعين»
        q=P[12]; k=[j for j,l in enumerate(q) if l[1].startswith('هو')][0]; ls=[[l[0]-900,*l[1:]] for l in q[k:]]+ls
    for h,s,c in paras(ls): Bk.append(['f%d'%(i-12),h,s])
for i in range(16,534):
    ls=P[i]; k=[j for j,l in enumerate(ls) if ismark(l[1])]
    if not k:
        for h,s,c in paras(ls,True) if i==467 else paras(ls): Bk.append([Bk[-1][0] if i==467 else '1','n' if i==467 else h,s])
        continue
    n=re.search(r'\d+',ls[k[0]][1])[0]
    for h,s,c in paras(ls[:k[0]]): Bk.append([n,h,s])
    for h,s,c in paras(ls[k[0]+1:],True): Bk.append([n,'n',s])
Bk=[b for b in Bk if b[2]!='اشاره']
# join a cut heading «… و...» with its continuation «...…»
J=[]
for b in Bk:
    if J and J[-1][1]=='h' and J[-1][2].endswith('...') and b[1]=='p' and re.match(r'\*? ?\( ?\d+ ?\) ?باب',b[2]):
        J[-1][2]=b[2].strip('* '); continue   # the full heading is printed right under the cut one
    if J and J[-1][1]=='h' and J[-1][2].endswith('...') and b[1]=='p' and b[2].startswith('...'):
        a,c=J[-1][2][:-3].rstrip(),b[2][3:].lstrip(); J[-1][2]=a+(' ' if not a.endswith(' و') else ' ')+c; continue
    J.append(b)
print('cut headings left',[b[2][-40:] for b in J if b[1]=='h' and '...' in b[2]])
S=restore([pre(b[2]) for b in J])
for b,s in zip(J,S):
    if b[1]=='n': s=re.sub(r'^(\d+) ?- ?',r'(\1) ',s)
    else: s=re.sub(r'⟦(\d+)⟧',r'(\1)',s)
    b[2]=re.sub(' +',' ',re.sub(' +([،.؛:])',r'\1',s.replace('⟦','(').replace('⟧',')')))
json.dump(J,open('blocks.json','w'),ensure_ascii=False)
if __name__=='__main__':
    print(len(J),'log',sum(log.values()),'unk',sum(unk.values()),unk.most_common(80)); print('\nSPLIT',sum(spl.values()),spl.most_common(120)); print('\nLOW',sum(low.values()),low.most_common(120))
    for b in J[:22]+[x for x in J if x[0] in('104','284','450','516')]: print(b)
