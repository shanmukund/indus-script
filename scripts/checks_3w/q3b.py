import numpy as np, json
exec(open('/home/claude/work_chk3w/chk.py').read().split('res=[]')[0])
res=json.load(open('/home/claude/work_chk3w/main.json'))
FR=root(220); fam={x for x in tok if x>60 and (x==220 or root(x)==FR)}
cb=clusters(220,fam)
def parts(cl):
    M,cats=mat(cb,cl); a=M[:len(cb)].sum(0); b=M[len(cb):].sum(0); a/=a.sum(); b/=b.sum(); d=np.abs(a-b)/2
    num=sum(d[i] for i,c in enumerate(cats) if c[1] in('N','2'))
    # merged numeral class per side
    mer=0
    for s in 'LR':
        ii=[i for i,c in enumerate(cats) if c[0]==s and c[1] in('N','2')]; mer+=abs(a[ii].sum()-b[ii].sum())/2
    return d.sum()-num, d.sum()-num+mer
for r in [x for x in res if x['R']==220]:
    m=r['m']; nn,mg=parts(clusters(m,fam)); c=[parts(clusters(x,fam)) for x,_,_,_ in r['ctrl']]
    print(m,'non-numeral part',round(nn,3),'controls below',sum(v[0]<=nn for v in c),'| numerals merged TVD',round(mg,3),'controls below',sum(v[1]<=mg for v in c),'ctrl ids',[x for x,_,_,_ in r['ctrl']])
