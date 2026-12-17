import json, itertools
import numpy as np
from collections import Counter
exec(open('/home/claude/work_chk3w/chk.py').read().split('res=[]')[0])
from scipy.stats import spearmanr
res=json.load(open('/home/claude/work_chk3w/main.json'))
# Q1a: does control TVD track control segment count?
for fam in (220,740,90):
    xs=[];ys=[]
    for r in res:
        if r['R']!=fam: continue
        for x,t,ns,tv in r['ctrl']: xs.append(ns); ys.append(tv)
        xs.append(r['nm']); ys.append(r['tvd'])
    rho,p=spearmanr(xs,ys); print('Q1a fam',fam,'spearman(segments,TVD) over members+controls rho',round(rho,2),'p',round(p,4),'n',len(xs))
for r in res:
    ns=[c[2] for c in r['ctrl']]
    print('  ',r['R'],r['m'],'member segs',r['nm'],'control segs median',int(np.median(ns)),'range',min(ns),max(ns))
# Q1b: subsample member & each control to same k segments, 200 draws, keep base full; also debias via own perm null
rng=np.random.default_rng(11)
out=[]
for r in res:
    R=r['R']; FR=root(R); fam={x for x in tok if x>60 and (x==R or root(x)==FR)}
    cb=clusters(R,fam)
    cm=clusters(r['m'],fam); cc={x:clusters(x,fam) for x,_,_,_ in r['ctrl']}
    k=min([len(cm)]+[len(v) for v in cc.values()])
    def sub(cl):
        v=[]
        for _ in range(200):
            idx=rng.choice(len(cl),k,replace=False)
            M,_=mat(cb,[cl[i] for i in idx]); v.append(tvdM(M,len(cb)))
        return float(np.mean(v))
    sm=sub(cm); sc=sorted(sub(v) for v in cc.values())
    # debiased: observed - permutation-null mean, for member and each control
    def deb(cl,seed):
        M,_=mat(cb,cl); o=tvdM(M,len(cb)); g=np.random.default_rng(seed); tot=M.sum(0); nl=[]
        for _ in range(1000):
            sel=g.permutation(len(M))[:len(cb)]; a=M[sel].sum(0); b=tot-a; nl.append(0.5*np.abs(a/a.sum()-b/b.sum()).sum())
        return o-np.mean(nl)
    dm=deb(cm,1); dc=sorted(deb(v,2) for v in cc.values())
    out.append(dict(R=R,m=r['m'],k=k,sub_m=sm,sub_ctrl_med=(sc[4]+sc[5])/2,sub_below=sum(v<=sm for v in sc),
                    deb_m=dm,deb_ctrl_med=(dc[4]+dc[5])/2,deb_below=sum(v<=dm for v in dc),raw_below=r['below']))
    o=out[-1]; print('Q1b',R,r['m'],'k',k,'sub member',round(sm,3),'sub ctrl med',round(o['sub_ctrl_med'],3),'below',o['sub_below'],
          '| debiased member',round(dm,3),'ctrl med',round(o['deb_ctrl_med'],3),'below',o['deb_below'],'| raw below',r['below'],flush=True)
json.dump(out,open('/home/claude/work_chk3w/q1.json','w'))
# Q2: exact test, member's count of controls at/below ~ Uniform{0..10} under exchangeability; sum over family members
def sum_pmf(n):
    pmf=np.array([1.0])
    for _ in range(n): pmf=np.convolve(pmf,np.ones(11)/11)
    return pmf
def binom_pool(s,n):  # alternative: Binomial(10n,0.5)
    from scipy.stats import binom; return binom.cdf(s,10*n,0.5)
for lab,key in (('raw','raw_below'),('subsampled','sub_below'),('debiased','deb_below')):
    for fam in (220,740,90):
        c=[o[key] for o in out if o['R']==fam]; s=sum(c); pmf=sum_pmf(len(c))
        print('Q2',lab,fam,'counts',c,'sum',s,'of max',10*len(c),'exact uniform-rank p(lower)=',round(pmf[:s+1].sum(),5),
              'p(upper)=',round(pmf[s:].sum(),5),'naive binomial p(lower)=',round(binom_pool(s,len(c)),6))
