from corp import *
V=collections.Counter()
for f,t in docs(): V.update(W.findall(DIA.sub('',t)))
K=collections.Counter()
for w,c in V.items(): K[key(w)]+=c
pickle.dump((dict(V),dict(K)),open('v.pkl','wb')); print(len(V))
