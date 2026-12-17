import csv, sys, json
import numpy as np
from collections import Counter, defaultdict
D='/home/claude/indus-script/'
F=D+'results/step3m/'
# ---- links
link={}
def addlinks(path, need_valid):
    for r in csv.DictReader(open(path)):
        if need_valid and r.get('valid')!='Y': continue
        s,b=r.get('sign','').strip(), r.get('base','').strip()
        if not s or not b: continue
        try: s,b=int(s),int(b)
        except ValueError: continue
        if s>60 and b>60 and s not in link: link[s]=b
addlinks(F+'family_labels.csv',True); addlinks(F+'family_extra_applied.csv',False); addlinks(F+'family_new_links.csv',False)
def root(x):
    seen=set()
    while x in link and x not in seen: seen.add(x); x=link[x]
    return x
# ---- segments
segs=set(); fulltok=Counter()
for r in csv.DictReader(open(D+'data/corpus/fuls_corpus_v3.csv')):
    cur=[]
    for t in r['signs'].split('-'):
        t=t.strip()
        if t.isdigit() and int(t) not in (0,999) and t not in('000','999'):
            cur.append(int(t)); fulltok[int(t)]+=1
        else:
            if len(cur)>=3: segs.add(tuple(cur))
            cur=[]
    if len(cur)>=3: segs.add(tuple(cur))
segs=sorted(segs)
tok=Counter(x for s in segs for x in s)
def ncls(y): return '2' if y==2 else ('N' if 1<=y<=60 else y)
def clusters(sign,fam):
    out=[]
    for s in segs:
        c=Counter()
        for i,x in enumerate(s):
            if x!=sign: continue
            if i>0 and s[i-1] not in fam: c[('L',ncls(s[i-1]))]+=1
            if i<len(s)-1 and s[i+1] not in fam: c[('R',ncls(s[i+1]))]+=1
        if c: out.append(c)
    return out
def mat(ca,cb):
    pool=Counter()
    for c in ca+cb: pool.update(c)
    keep=set()
    for side in 'LR':
        items=sorted([(v,k) for k,v in pool.items() if k[0]==side], key=lambda z:-z[0])
        # Counter.most_common tie order = insertion; emulate loosely, check sensitivity later
        keep|={k for v,k in items[:12]}
    cats=sorted({(k if k in keep else (k[0],'other')) for k in pool}, key=str)
    ix={k:i for i,k in enumerate(cats)}
    M=np.zeros((len(ca)+len(cb),len(cats)))
    for r,c in enumerate(ca+cb):
        for k,v in c.items(): M[r,ix[k if k in keep else (k[0],'other')]]+=v
    return M,cats
def tvdM(M,na):
    a=M[:na].sum(0); b=M[na:].sum(0)
    return 0.5*np.abs(a/a.sum()-b/b.sum()).sum()
def perm_p(M,na,obs,n=10000,seed=1):
    rng=np.random.default_rng(seed); tot=M.sum(0); ge=0; null=[]
    for _ in range(n):
        sel=rng.permutation(len(M))[:na]; a=M[sel].sum(0); b=tot-a
        t=0.5*np.abs(a/a.sum()-b/b.sum()).sum(); null.append(t)
        ge+= t>=obs-1e-12
    return (ge+1)/(n+1), float(np.mean(null))
res=[]
for R in (220,740,90):
    FR=root(R); fam={x for x in tok if x>60 and (x==R or root(x)==FR)}
    mem=sorted(x for x in fam if x!=R and tok[x]>=30)
    cb=clusters(R,fam)
    for m in mem:
        cm=clusters(m,fam); M,_=mat(cb,cm); obs=tvdM(M,len(cb))
        p,nullmean=perm_p(M,len(cb),obs,seed=m)
        cand=sorted((x for x in tok if x>60 and x not in fam), key=lambda x:(abs(tok[x]-tok[m]),x))[:10]
        ctrl=[]
        for x in cand:
            cx=clusters(x,fam); Mx,_=mat(cb,cx); ctrl.append((x,tok[x],len(cx),tvdM(Mx,len(cb))))
        cv=sorted(c[3] for c in ctrl)
        res.append(dict(R=R,m=m,nb=len(cb),nm=len(cm),tok=tok[m],tvd=obs,p=p,nullmean=nullmean,ctrl=ctrl,
            med_upper=cv[5],med_true=(cv[4]+cv[5])/2,below=sum(v<=obs+1e-12 for v in cv)))
        r=res[-1]
        print(R,m,r['nb'],r['nm'],round(obs,3),round(p,4),'med5',round(cv[5],3),'medtrue',round(r['med_true'],3),'below',r['below'],'null',round(nullmean,3),flush=True)
json.dump(res,open('/home/claude/work_chk3w/main.json','w'),default=str)
