import sys; sys.argv=['x','filter_then_last']
exec(open('/home/claude/work_check3q/check.py').read().split("if __name__")[0])
import collections, random, numpy as np
ip=[(b,m) for s,b,m in indus_pairs]; gpp=[(b,m) for _,b,m,c,p in gp]
def d(pairs,K,merge,rule,draws=5000,seed=11,distinct=False):
    if distinct: pairs=list(dict.fromkeys(pairs))
    bm=collections.defaultdict(list)
    for b,m in pairs:
        if merge and m=='doubled': m='branch'
        bm[b].append(m)
    if distinct: bm={b:list(dict.fromkeys(v)) for b,v in bm.items()}
    bs=[b for b in bm if len(bm[b])>=K]; rng=random.Random(seed); res=[]
    for _ in range(draws):
        s={b:rng.sample(bm[b],K) for b in bs}
        if rule=='pairs_first': top=collections.Counter(m for b in bs for m in s[b]).most_common(1)[0][0]; cov=sum(top in s[b] for b in bs)
        elif rule=='pairs_randtie':
            c=collections.Counter(m for b in bs for m in s[b]); mx=max(c.values()); top=rng.choice(sorted(k for k,v in c.items() if v==mx)); cov=sum(top in s[b] for b in bs)
        elif rule=='bases':
            c=collections.Counter(m for b in bs for m in set(s[b])); cov=max(c.values())
        res.append(cov/len(bs))
    r=np.array(res); return len(bs),round(r.mean(),3),round(np.percentile(r,2.5),3),round(np.percentile(r,97.5),3)
for K in (3,2):
  for nm,p in (('Indus',ip),('Graffiti',gpp)):
    for merge in (False,True):
      print(K,nm,merge,[ (rule,d(p,K,merge,rule)) for rule in ('pairs_first','pairs_randtie','bases')])
print('--- distinct (base,mark) only, rule=bases ---')
for K in (3,2):
  for nm,p in (('Indus',ip),('Graffiti',gpp)):
    for merge in (False,True):
      print(K,nm,merge,d(p,K,merge,'bases',distinct=True), d(p,K,merge,'pairs_first',distinct=True))
