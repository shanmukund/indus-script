import csv, sys, collections, itertools, math, random
import numpy as np
rows=[[c.strip() for c in r if c.strip()] for r in csv.reader(open(sys.argv[1]))]
texts=[r[::-1] for r in rows]
NS=int(sys.argv[3])
def build(mode):
    S=[];E=[]
    for t in texts:
        end=t[-1]; pre=t[:-1]
        if mode=='full':
            if len(pre)<2: continue
            st=tuple(pre)
        elif mode=='k2':
            if len(pre)<2: continue
            st=tuple(pre[-2:])
        else:
            st=tuple(pre[-1:])
        S.append(st);E.append(end)
    return S,E
def stats(S,E):
    d=collections.defaultdict(set)
    for s,e in zip(S,E): d[s].add(e)
    alt=sum(1 for v in d.values() if len(v)>=2)
    pc=collections.Counter()
    for v in d.values():
        if len(v)>=2:
            for p in itertools.combinations(sorted(v,key=int),2): pc[p]+=1
    return len(d),alt,pc
def H_cond(S,E):
    j=collections.Counter(zip(S,E)); m=collections.Counter(S); n=len(S)
    return -sum(c/n*math.log2(c/m[s]) for (s,e),c in j.items())
rng=random.Random(int(sys.argv[2]))
for mode in ['full','k2','k1']:
    S,E=build(mode); nd,alt,pc=stats(S,E)
    nullalt=[];nullpc=collections.defaultdict(list);H0=[]
    Hobs=H_cond(S,E)
    E2=E[:]
    big=[p for p,c in pc.items() if c>=2]
    sums=collections.Counter(); ge=collections.Counter()
    for i in range(NS):
        rng.shuffle(E2); _,a,q=stats(S,E2); nullalt.append(a)
        for p,c in pc.items():
            sums[p]+=q.get(p,0)
            if q.get(p,0)>=c: ge[p]+=1
        if i<200: H0.append(H_cond(S,E2))
    print(f'== {mode}: texts {len(S)} stems {nd} alternate {alt} null median {np.median(nullalt)} min {min(nullalt)} max {max(nullalt)}  #shuffles>=obs {sum(a>=alt for a in nullalt)}')
    ps=[]
    for p,c in sorted(pc.items(),key=lambda x:-x[1]):
        if c>=3:
            pv=(ge[p]+1)/(NS+1); ps.append((p,c,sums[p]/NS,pv))
    print(' pairs>=3:',len(ps))
    for p,c,ex,pv in sorted(ps,key=lambda x:x[3])[:15]:
        print(f'  {p} obs {c} exp {ex:.3f} p {pv:.4f} bonf {min(1,pv*len(ps)):.3f}')
    for want in [('526','527'),('400','621'),('90','679'),('405','407'),('140','590')]:
        if want in pc: print('  chk',want,pc[want],round(sums[want]/NS,3),round((ge[want]+1)/(NS+1),4))
    print(f' H(end|stem) obs {Hobs:.3f} shuffled mean {np.mean(H0):.3f} sd {np.std(H0):.3f}  H(end) {H_cond([0]*len(E),E):.3f}')
