import csv,sys,collections,random
rows=[tuple(c.strip() for c in r if c.strip())[::-1] for r in csv.reader(open(sys.argv[1]))]
rng=random.Random(2027); NS=20000
for mode,pairs in [('k1',[('140','590')]),('k2',[('400','621'),('90','679'),('405','407')])]:
    S=[];E=[]
    for t in rows:
        pre=t[:-1]
        if mode=='k2' and len(pre)<2: continue
        S.append(pre[-2:] if mode=='k2' else pre[-1:]);E.append(t[-1])
    want=set(x for p in pairs for x in p)
    idx=[i for i,e in enumerate(E)]
    def cnt(E):
        d=collections.defaultdict(set)
        for s,e in zip(S,E):
            if e in want: d[s].add(e)
        return {p:sum(1 for v in d.values() if p[0] in v and p[1] in v) for p in pairs}
    obs=cnt(E); ge=collections.Counter(); E2=E[:]
    for _ in range(NS):
        rng.shuffle(E2); q=cnt(E2)
        for p in pairs:
            if q[p]>=obs[p]: ge[p]+=1
    for p in pairs: print(mode,p,obs[p],'p',(ge[p]+1)/(NS+1))
