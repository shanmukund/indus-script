import csv,glob,os,sys,math,random
from collections import Counter,defaultdict
import numpy as np
D='/home/claude/work/ctrl'
def load(f):
    out=[];seen=set()
    for row in csv.reader(open(f,encoding='utf-8-sig')):
        s=tuple(c.strip() for c in row if c.strip()!='')
        if 'Indus' in f: s=s[::-1]
        if 2<=len(s)<=13 and s not in seen: seen.add(s); out.append(s)
    return out
def pos_share(S):
    c=Counter();f=Counter();l=Counter();m=Counter()
    for s in S:
        for i,x in enumerate(s):
            c[x]+=1
            if i==0: f[x]+=1
            elif i==len(s)-1: l[x]+=1
            else: m[x]+=1
    k=[x for x in c if c[x]>=10]
    if not k: return float('nan')
    return sum(1 for x in k if f[x]/c[x]>=.7 or l[x]/c[x]>=.7 or m[x]/c[x]>=.9)/len(k)
def condH(pen,last):
    j=Counter(zip(pen,last));p=Counter(pen);n=len(pen)
    return -sum(v/n*math.log2(v/p[a]) for (a,b),v in j.items())
def alt(pen,last):
    d=defaultdict(set)
    for a,b in zip(pen,last): d[a].add(b)
    return sum(1 for v in d.values() if len(v)>=2)
def metrics(S,rng):
    pen=[s[-2] for s in S];last=[s[-1] for s in S]
    h=condH(pen,last);hs=[];al=[]
    L=list(last)
    for _ in range(30): rng.shuffle(L);hs.append(condH(pen,L))
    for _ in range(100): rng.shuffle(L);al.append(alt(pen,L))
    return pos_share(S),h/np.mean(hs),alt(pen,last)/np.median(al)
def sample(S,target,rng):
    by=defaultdict(list)
    for s in S: by[len(s)].append(s)
    out=[]
    for L,k in target.items():
        pool=by.get(L,[])
        out+= pool if len(pool)<=k else rng.sample(pool,k)
    return out
rng=random.Random(20261213)
ind=load(D+'/25_Undeciphered(Indus).csv');tgt=Counter(len(s) for s in ind)
print('Indus n',len(ind),sorted(tgt.items()))
res={}
for f in sorted(glob.glob(D+'/*.csv')):
    nm=os.path.basename(f)[:-4];S=load(f)
    if 'Indus' in f:
        r=[metrics(ind,rng) for _ in range(3)];n=len(ind)
    else:
        r=[];ns=[]
        for _ in range(10):
            sm=sample(S,tgt,rng);ns.append(len(sm));r.append(metrics(sm,rng))
        n=np.mean(ns)
    r=np.array(r);m=r.mean(0);sd=r.std(0)
    nsig=len({x for s in S for x in s})
    res[nm]=m
    print(f'{nm:28s} n={n:6.0f} signs={nsig:5d} pos={m[0]:.3f} cl={m[1]:.3f}(sd{sd[1]:.3f}) alt={m[2]:.3f}(sd{sd[2]:.3f})')
for k,i in [('closing_lock',1),('alt',2)]:
    print(k,'rank order:',[ (n.split('_',1)[-1],round(v[i],3)) for n,v in sorted(res.items(),key=lambda t:t[1][i])][:5])
print('Indus subsample n=1300')
for t in range(5):
    sm=rng.sample(ind,1300);print(['%.3f'%x for x in metrics(sm,rng)])
