import csv, random, collections
R='/home/claude/indus-script/'
segs=[]
for row in csv.DictReader(open(R+'data/corpus/fuls_corpus_v3.csv')):
    s=(row['signs'] or '').strip()
    toks=[t.strip() for t in s.split('-')] if s else []
    cur=[]
    for t in toks:
        if t.isdigit() and t not in ('000','999'):
            cur.append(int(t))
        else:
            if len(cur)>=3: segs.append(tuple(cur))
            cur=[]
    if len(cur)>=3: segs.append(tuple(cur))
link={}
def load(fn,filt=None):
    for r in csv.DictReader(open(R+'results/step3m/'+fn)):
        if filt and not filt(r): continue
        try: a=int(r['sign']); b=int(r['base'])
        except: continue
        if a>60 and b>60 and a not in link: link[a]=b
load('family_labels.csv',lambda r:r['valid'].strip()=='Y')
load('family_extra_applied.csv'); load('family_new_links.csv')
def root(x):
    seen=set()
    while x in link and x not in seen: seen.add(x); x=link[x]
    return x
allsigns={x for s in segs for x in s}|set(link)
FISH={x for x in allsigns if x>60 and root(x)==220}|{220}
P={220}; M={231,233,235,240}
print('fish family',len(FISH),sorted(FISH))
def toks(segl,fexclM=False):
    out=[]
    for si,s in enumerate(segl):
        for i,x in enumerate(s):
            if x in P or x in M:
                nb=[s[j] for j in (i-1,i+1) if 0<=j<len(s)]
                N=any(1<=y<=60 and y!=2 for y in nb)
                T=any(y==2 for y in nb)
                F=any(y in FISH for y in nb)
                F2=any(y in FISH and (y==220 or y not in M) for y in nb)
                out.append((si,1 if x in P else 0,N,T,F,F2))
    return out
rng=random.Random(1)
def tokperm(t,k,n=10000):
    lab=[r[1] for r in t]; v=[r[k] for r in t]
    def stat(l):
        a=[vv for vv,ll in zip(v,l) if ll]; b=[vv for vv,ll in zip(v,l) if not ll]
        return sum(a)/len(a)-sum(b)/len(b), sum(a)/len(a), sum(b)/len(b)
    obs,pa,pb=stat(lab); c=0; l=lab[:]
    for _ in range(n):
        rng.shuffle(l)
        if abs(stat(l)[0])>=abs(obs)-1e-12: c+=1
    return pa,pb,(c+1)/(n+1)
def clusterperm(t,k,n=10000):
    # unit = segment: per segment, mean of property over its P tokens and M tokens.
    # statistic: mean over segments having P of P-share minus mean over segments having M of M-share.
    # permutation: shuffle token labels WITHIN... no: permute whole segments? use two-sample at segment level
    by=collections.defaultdict(lambda:[[],[]])
    for r in t: by[r[0]][r[1]].append(r[k])
    Pv=[sum(v[1])/len(v[1]) for v in by.values() if v[1]]
    Mv=[sum(v[0])/len(v[0]) for v in by.values() if v[0]]
    obs=sum(Pv)/len(Pv)-sum(Mv)/len(Mv)
    allv=Pv+Mv; nP=len(Pv); c=0
    for _ in range(n):
        rng.shuffle(allv)
        d=sum(allv[:nP])/nP-sum(allv[nP:])/(len(allv)-nP)
        if abs(d)>=abs(obs)-1e-12: c+=1
    return sum(Pv)/len(Pv),sum(Mv)/len(Mv),(c+1)/(n+1),nP,len(Mv)
def segtoggle(t,k,n=10000):
    # cluster-preserving: swap P/M labels? Alternative: permute segment-level values of each token cluster.
    # Restricted test: only segments containing ONLY P or ONLY M signs (pure segments), shuffle segment group labels; stat token-weighted.
    by=collections.defaultdict(list)
    for r in t: by[r[0]].append(r)
    units=[]
    for s,rs in by.items():
        g={r[1] for r in rs}
        if len(g)==1: units.append((g.pop(),sum(r[k] for r in rs),len(rs)))
    def stat(labs):
        a=[(u[1],u[2]) for u,l in zip(units,labs) if l]; b=[(u[1],u[2]) for u,l in zip(units,labs) if not l]
        return sum(x for x,_ in a)/sum(y for _,y in a)-sum(x for x,_ in b)/sum(y for _,y in b)
    labs=[u[0] for u in units]; obs=stat(labs); c=0; l=labs[:]
    for _ in range(n):
        rng.shuffle(l)
        if abs(stat(l))>=abs(obs)-1e-12: c+=1
    mixed=len(by)-len(units)
    return obs,(c+1)/(n+1),sum(labs),len(labs)-sum(labs),mixed
for name,sl in (('all',segs),('distinct',list(dict.fromkeys(segs)))):
    t=toks(sl); nP=sum(r[1] for r in t)
    print(f'\n== {name}: segments {len(sl)}  P tokens {nP}  M tokens {len(t)-nP}')
    for k,lab in ((2,'N'),(3,'T'),(4,'F'),(5,'F_noMM')):
        pa,pb,p=tokperm(t,k)
        cp=clusterperm(t,k)
        sg=segtoggle(t,k)
        print(f'{lab}: token P {pa:.3f} M {pb:.3f} diff {pa-pb:+.3f} p {p:.4f} | segment-mean P {cp[0]:.3f} ({cp[3]} segs) M {cp[1]:.3f} ({cp[4]} segs) p {cp[2]:.4f} | pure-seg label perm diff {sg[0]:+.3f} p {sg[1]:.4f} (Pseg {sg[2]} Mseg {sg[3]} mixed {sg[4]})')
