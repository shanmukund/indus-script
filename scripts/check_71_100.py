import csv,sys
from collections import defaultdict
def load(p):
    rows=list(csv.DictReader(open(p,newline='',encoding='utf-8')))
    seen=defaultdict(int); d={}; order=[]
    for r in rows:
        k=(r['id'].strip(),seen[r['id'].strip()]); seen[r['id'].strip()]+=1
        d[k]=r; order.append(k)
    return rows,d,order
def toks(s):
    out=[]
    for t in s.strip().split('-'):
        t=t.strip()
        if t=='': continue
        out.append(t.lstrip('0') or '0')
    return out
JAR={'740','741','742','745'}
for b in ['71_85','86_100']:
    ra,da,oa=load(f'/home/claude/transcribe/A_{b}.csv'); rb,db,_=load(f'/home/claude/transcribe/B_{b}.csv')
    keys=[k for k in oa if k in db]
    meta=cnt=jar=diff=0; m=tot=0
    for k in keys:
        a,c=da[k],db[k]
        if all(a[f].strip()==c[f].strip() for f in ['cisi','type','dir','cpl']): meta+=1
        sa,sb=toks(a['signs']),toks(c['signs'])
        if len(sa)==len(sb):
            cnt+=1; tot+=len(sa); m+=sum(x==y for x,y in zip(sa,sb))
        ja=bool(sa) and sa[-1] in JAR; jb=bool(sb) and sb[-1] in JAR
        if ja==jb: jar+=1
        if sa!=sb: diff+=1
    print(b,len(ra),len(rb),len(keys),meta,cnt,jar,f"{m}/{tot}",round(m/tot,3) if tot else None,diff)
