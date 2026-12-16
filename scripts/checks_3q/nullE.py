import sys,collections,itertools,random,numpy as np
sys.argv=['x','filter_then_last']
exec(open('/home/claude/work_check3q/check.py').read().split("if __name__")[0])
def jac(s,bs): return float(np.mean([len(s[a]&s[b])/len(s[a]|s[b]) for a,b in itertools.combinations(bs,2)]))
ip=[(b,m) for s,b,m in indus_pairs]; gpp=[(b,m) for _,b,m,c,p in gp]
S={'Indus all':ip,'Indus no other':[x for x in ip if x[1]!='other'],'Indus stroke':[x for x in ip if x[1] in STROKE],
   'Graffiti all':gpp,'Graffiti no other':[x for x in gpp if x[1]!='other'],'Graffiti stroke':[x for x in gpp if x[1] in STROKE]}
rng=random.Random(3)
for k,p in S.items():
    p=list(dict.fromkeys(p)); bm=collections.defaultdict(set)
    for b,m in p: bm[b].add(m)
    two=[b for b in bm if len(bm[b])>=2]; inv=sorted(set(m for _,m in p)); obs=jac(bm,two)
    v=np.array([jac({b:set(rng.sample(inv,len(bm[b]))) for b in two},two) for _ in range(3000)])
    print(k,'obs %.3f uniform-null %.3f p %.4f'%(obs,v.mean(),((v>=obs).sum()+1)/3001))
# Tamil-like full paradigm under curveball: no swaps possible
