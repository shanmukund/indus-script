import csv,pickle,random,math,statistics as st,collections as C
res,sel=pickle.load(open('seals2.pkl','rb'))
comp,seals=res['concat']; seals=[list(s) for s in seals]
rows=[[c.strip() for c in r if c.strip()][::-1] for r in csv.reader(open('/home/claude/indus-script/data/25_Undeciphered(Indus).csv',encoding='utf-8-sig'))]
rows=[r for r in rows if r]
ind=sorted({tuple(r) for r in rows if 2<=len(r)<=13}); ind=[list(s) for s in ind]
print('indus rows',len(rows),'indus kept',len(ind))
def H(pairs):
    j=C.Counter(pairs); m=C.Counter(a for a,b in pairs); n=len(pairs)
    return -sum(c/n*math.log2(c/m[a]) for (a,b),c in j.items())
def alt(pairs):
    d=C.defaultdict(set)
    for a,b in pairs: d[a].add(b)
    return sum(len(v)>=2 for v in d.values())
def metrics(S,rng):
    cnt=C.Counter(); pos=C.defaultdict(lambda:[0,0,0])
    for s in S:
        for i,t in enumerate(s):
            cnt[t]+=1; pos[t][0 if i==0 else 2 if i==len(s)-1 else 1]+=1
    el=[t for t in cnt if cnt[t]>=10]
    ps=sum(1 for t in el if pos[t][0]/cnt[t]>=.7 or pos[t][2]/cnt[t]>=.7 or pos[t][1]/cnt[t]>=.9)/len(el) if el else float('nan')
    pen=[s[-2] for s in S]; last=[s[-1] for s in S]
    h0=H(list(zip(pen,last))); a0=alt(list(zip(pen,last)))
    hs=[];as_=[]
    for k in range(100):
        L=last[:]; rng.shuffle(L); p=list(zip(pen,L))
        if k<30: hs.append(H(p))
        as_.append(alt(p))
    cc=C.Counter(last).most_common(1)[0][1]/len(S)
    return dict(n=len(S),ps=ps,lock=h0/st.mean(hs),alt=a0/st.median(as_),cc=cc)
def match(src,target,rng):
    bl=C.defaultdict(list)
    for s in src: bl[len(s)].append(s)
    tl=C.Counter(len(s) for s in target); out=[]
    for L,c in tl.items(): g=bl.get(L,[]); out+= rng.sample(g,min(c,len(g)))
    return out
def avg(runs):
    k=runs[0].keys(); return {x:(st.mean(r[x] for r in runs), st.pstdev(r[x] for r in runs)) for x in k}
def show(name,d):
    print(f"{name:38s}"+"  ".join(f"{k}={m:.3f}±{s:.3f}" if k!='n' else f"n={m:.0f}" for k,(m,s) in d.items()))
rng=random.Random(20261213)
seal_runs=[metrics(match(seals,ind,rng),rng) for _ in range(10)]
show('Seals matched (10 samples)',avg(seal_runs))
show('Indus full',avg([metrics(ind,rng) for _ in range(5)]))
# robustness
show('Indus subsample n=705 (x20)',avg([metrics(rng.sample(ind,705),rng) for _ in range(20)]))
i613=[s for s in ind if len(s)>=6]
show(f'Indus len 6-13 (n={len(i613)})',avg([metrics(i613,rng) for _ in range(5)]))
show('Indus n=705 matched to seal len dist',avg([metrics(match(ind,match(seals,ind,rng),rng),rng) for _ in range(10)]))
show('Seals all unmatched',avg([metrics(seals,rng) for _ in range(5)]))
show('Seals random n=705 unmatched (x10)',avg([metrics(rng.sample(seals,705),rng) for _ in range(10)]))
s613=[s for s in seals if len(s)>=6]
show(f'Seals len 6-13 (n={len(s613)})',avg([metrics(s613,rng) for _ in range(5)]))
print('length dist indus',sorted(C.Counter(len(s) for s in ind).items()))
print('length dist seals',sorted(C.Counter(len(s) for s in seals).items()))
lc=C.Counter(s[-1] for s in seals); print('seal top last tokens',lc.most_common(8))
pc=C.Counter((s[-2],s[-1]) for s in seals); print('seal top closing pairs',pc.most_common(8))
