import csv, random, sys
from collections import Counter
P={'151':('90','790'),'194':('792','923'),'462':('385','460'),'628':('625','450'),'944':('220','575')}
rows=list(csv.DictReader(open('/home/claude/indus-script/data/corpus/fuls_corpus_v3.csv',encoding='utf-8')))
segs=[];raw=Counter()
for r in rows:
    s=(r['signs'] or '').strip()
    if not s: continue
    cur=[]
    for t in s.split('-'):
        t=t.strip()
        raw[t]+=1
        if t in('000','999') or not t.isdigit():
            if len(cur)>=3: segs.append(tuple(cur))
            cur=[]
        else: cur.append(t)
    if len(cur)>=3: segs.append(tuple(cur))
u=list(dict.fromkeys(segs))
print('segments',len(segs),'unique',len(u),'tokens',sum(map(len,u)))
c=Counter(t for s in u for t in s)
def stats(S,a,b):
    both=sum(1 for s in S if a in s and b in s)
    adj=sum(1 for s in S for i in range(len(s)-1) if {s[i],s[i+1]}=={a,b})
    return both,adj
obs={k:stats(u,*v) for k,v in P.items()}
pool=[t for s in u for t in s]; L=[len(s) for s in u]
rng=random.Random(int(sys.argv[1]) if len(sys.argv)>1 else 1)
dist={k:([],[]) for k in P}
for _ in range(1000):
    rng.shuffle(pool); S=[];i=0
    for l in L: S.append(pool[i:i+l]); i+=l
    for k,(a,b) in P.items():
        bo,ad=stats(S,a,b); dist[k][0].append(bo); dist[k][1].append(ad)
for k,(a,b) in P.items():
    bo,ad=dist[k]
    print(k,'tok',c[k],c[a],c[b],'| raw',raw[k],raw[a],raw[b],'| both',obs[k][0],'exp %.2f'%(sum(bo)/1000),
      'P(both<=obs) %.3f'%(sum(x<=obs[k][0] for x in bo)/1000),
      '| adj',obs[k][1],'exp %.2f'%(sum(ad)/1000),'P(adj=0) %.3f'%(sum(x==0 for x in ad)/1000))
