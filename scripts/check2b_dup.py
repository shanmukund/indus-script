import csv,sys,collections,random,math
rows=[tuple(c.strip() for c in r if c.strip())[::-1] for r in csv.reader(open(sys.argv[1]))]
c=collections.Counter(rows); print('texts',len(rows),'distinct texts',len(c),'texts that are repeats',len(rows)-len(c))
u=list(c)
rng=random.Random(99)
def run(T,mode,NS=500):
    S=[];E=[]
    for t in T:
        pre=t[:-1]
        if mode!='k1' and len(pre)<2: continue
        S.append(pre[-2:] if mode=='k2' else pre[-1:] if mode=='k1' else pre);E.append(t[-1])
    def alt(E):
        d=collections.defaultdict(set)
        for s,e in zip(S,E): d[s].add(e)
        return sum(len(v)>1 for v in d.values())
    a=alt(E);E2=E[:];nl=[]
    for _ in range(NS): rng.shuffle(E2); nl.append(alt(E2))
    nl.sort(); print(mode,'n',len(S),'alt',a,'null med',nl[NS//2],'max',nl[-1],'#>=obs',sum(x>=a for x in nl))
for m in ['full','k2','k1']: run(u,m)
