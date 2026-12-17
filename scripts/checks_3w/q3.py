import numpy as np
from collections import Counter
exec(open('/home/claude/work_chk3w/chk.py').read().split('res=[]')[0])
FR=root(220); fam={x for x in tok if x>60 and (x==220 or root(x)==FR)}
def stats(signs):
    tk=0; adjN=0; adj2=0; nb=Counter(); nbf=Counter()
    for s in segs:
        for i,x in enumerate(s):
            if x not in signs: continue
            tk+=1; ns=[(side,s[j]) for side,j in (('L',i-1),('R',i+1)) if 0<=j<len(s)]
            adjN+=any(ncls(y)=='N' for _,y in ns); adj2+=any(y==2 for _,y in ns)
            for side,y in ns:
                nb[(side,ncls(y))]+=1
                if y not in fam: nbf[(side,ncls(y))]+=1
    tot=sum(nb.values()); totf=sum(nbf.values())
    def sh(c,t,cl,side=None): return sum(v for k,v in c.items() if k[1]==cl and (side is None or k[0]==side))/t
    return dict(tokens=tk,tok_adj_N=adjN/tk,tok_adj_2=adj2/tk,
        nb_N=sh(nb,tot,'N'),nb_2=sh(nb,tot,'2'),nbF_N=sh(nbf,totf,'N'),nbF_2=sh(nbf,totf,'2'),
        L_N=sh(nbf,totf,'N','L'),R_N=sh(nbf,totf,'N','R'),L_2=sh(nbf,totf,'2','L'),R_2=sh(nbf,totf,'2','R'))
for lab,S in (('220',{220}),('231/233/235/240',{231,233,235,240}),('226',{226}),('255',{255})):
    print(lab,{k:(round(v,3) if isinstance(v,float) else v) for k,v in stats(S).items()})
# per-class breakdown of 220 vs each marked fish, family-dropped neighbours, after top-12 folding
res=__import__('json').load(open('/home/claude/work_chk3w/main.json'))
cb=clusters(220,fam)
for m in (231,233,235,240,226,255):
    cm=clusters(m,fam); M,cats=mat(cb,cm); a=M[:len(cb)].sum(0); b=M[len(cb):].sum(0); a/=a.sum(); b/=b.sum()
    d=sorted(zip(np.abs(a-b)/2,cats,a,b),key=lambda z:-z[0])
    tv=sum(z[0] for z in d)
    print(m,'TVD',round(tv,3),'numeral contribution (N,2 both sides)',round(sum(z[0] for z in d if z[1][1] in('N','2')),3),
          'top:',[(z[1],round(z[2],2),round(z[3],2)) for z in d[:5]])
# what do controls look like on N? e.g. controls of 233
r=[x for x in res if x['m']==233][0]
for x,_,_,tv in r['ctrl']:
    cx=clusters(x,fam); M,cats=mat(cb,cx); a=M[:len(cb)].sum(0); b=M[len(cb):].sum(0); a/=a.sum(); b/=b.sum()
    d=sorted(zip(np.abs(a-b)/2,cats,a,b),key=lambda z:-z[0])
    print(' ctrl',x,'TVD',round(tv,3),'numeral contrib',round(sum(z[0] for z in d if z[1][1] in('N','2')),3),'non-numeral',round(sum(z[0] for z in d if z[1][1] not in('N','2')),3))
