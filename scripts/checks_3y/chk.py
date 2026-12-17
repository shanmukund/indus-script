import csv, random, sys
from collections import Counter, defaultdict
B='/home/claude/indus-script/'
STROKE={'tick_inside','ticks_inside','tick_outside','ticks_around','cap','crossing','inner_bar','loop'}
COMP={'held_object','fusion','enclosure','branch','doubled'}; RED={'form_variant','fill','other'}
mark={}
for f in ['family_labels','family_extra_applied','family_new_links']:
    for r in csv.DictReader(open(B+'results/step3m/'+f+'.csv')):
        if f=='family_labels' and r.get('valid')!='Y': continue
        if not r.get('base','').strip() or not r.get('mark','').strip(): continue
        s=int(r['sign'])
        if s<=60 or s in mark: continue
        m=r['mark'].strip()
        mark[s]='stroke' if m in STROKE else 'compound' if m in COMP else 'redrawn' if m in RED else 'base'
rows=list(csv.DictReader(open(B+'data/corpus/fuls_corpus_v3.csv')))
def toks(s): return [int(x) for x in s.split('-') if x.strip().isdigit() and x.strip() not in('000','999')]
allc=Counter(t for r in rows for t in toks(r['signs']))
G=('SEAL','TAB','POT','TAG')
art=defaultdict(list); meta={}
for r in rows:
    g=r['type'].split(':')[0]
    if g not in G: continue
    k=(r['site'],r['id']); art[k]+=toks(r['signs']); meta[k]=(r['site'],g)
def dedup(keys):
    seen=set(); out=[]
    for k in keys:
        if not art[k]: continue
        key=(meta[k][1],tuple(art[k]))
        if key in seen: continue
        seen.add(key); out.append(k)
    return out
def meas(keys, excl=()):
    T=[t for k in keys for t in art[k]]
    nn=[t for t in T if t>60 and t not in excl]
    d={'n':len(keys),'tok':len(T)}
    for c in ('stroke','compound','redrawn'): d[c]=sum(mark.get(t)==c for t in nn)/len(nn)
    d['rare']=sum(allc[t]<=5 for t in T)/len(T)
    return d
allk=sorted(art)
D=dedup(allk)
print('mark classes',Counter(mark.values()))
for g in G:
    m=meas([k for k in D if meta[k][1]==g]); print(g,m['n'],m['tok'],*('%.4f'%m[c] for c in('stroke','compound','redrawn','rare')))
# also empty artefacts check
print('artefacts w/o tokens', sum(1 for k in allk if not art[k]))
def stroke_of(keys,excl=()):
    nn=[t for k in keys for t in art[k] if t>60 and t not in excl]
    return sum(mark.get(t)=='stroke' for t in nn)/len(nn)
rng=random.Random(1)
for site in ('Harappa','Mohenjo-daro'):
    ks=[k for k in D if meta[k][0]==site and meta[k][1] in('SEAL','TAB')]
    S=[k for k in ks if meta[k][1]=='SEAL']; Tb=[k for k in ks if meta[k][1]=='TAB']
    obs=stroke_of(S)-stroke_of(Tb)
    # precompute
    a=[(sum(t>60 for t in art[k]),sum(t>60 and mark.get(t)=='stroke' for t in art[k])) for k in ks]
    nS=len(S); idx=list(range(len(ks))); ge=0; N=2000
    for _ in range(N):
        rng.shuffle(idx); s=idx[:nS]; o=idx[nS:]
        sv=sum(a[i][1] for i in s)/sum(a[i][0] for i in s); ov=sum(a[i][1] for i in o)/sum(a[i][0] for i in o)
        if abs(sv-ov)>=abs(obs): ge+=1
    print(site,'seal %.3f tab %.3f'%(stroke_of(S),stroke_of(Tb)),'nS',len(S),'nT',len(Tb),'p',(ge+1)/(N+1))
# richness
for g in ('SEAL','TAB'):
    T=[t for k in D if meta[k][1]==g for t in art[k]]
    r2=random.Random(0); print(g,'richness1000',sum(len(set(r2.sample(T,1000))) for _ in range(200))/200)
# Q1 leave-one-out
S=[k for k in D if meta[k][1]=='SEAL']; Tb=[k for k in D if meta[k][1]=='TAB']
cnt=Counter(t for k in S+Tb for t in art[k] if mark.get(t)=='stroke')
top=[s for s,_ in cnt.most_common(10)]
cS=Counter(t for k in S for t in art[k]); cT=Counter(t for k in Tb for t in art[k])
print('base gap %.4f (%.4f vs %.4f)'%(stroke_of(S)-stroke_of(Tb),stroke_of(S),stroke_of(Tb)))
for s in top: print('drop',s,'seal n',cS[s],'tab n',cT[s],'gap %.4f'%(stroke_of(S,{s})-stroke_of(Tb,{s})))
print('drop all10 gap %.4f (%.4f vs %.4f)'%(stroke_of(S,set(top))-stroke_of(Tb,set(top)),stroke_of(S,set(top)),stroke_of(Tb,set(top))))
fish={231,233,235,240,741}; print('fish/741 marks',{s:mark.get(s) for s in fish})
print('drop fish+741 gap %.4f'%(stroke_of(S,fish)-stroke_of(Tb,fish)))
# within site too for all10
for site in ('Harappa','Mohenjo-daro'):
    s1=[k for k in S if meta[k][0]==site]; t1=[k for k in Tb if meta[k][0]==site]
    print(site,'drop10 seal %.3f tab %.3f'%(stroke_of(s1,set(top)),stroke_of(t1,set(top))))
# Q2 length bins (length = all tokens in artefact)
def L(k): return len(art[k])
bins=[(1,2),(3,3),(4,4),(5,5),(6,99)]
for lo,hi in bins:
    s1=[k for k in S if lo<=L(k)<=hi]; t1=[k for k in Tb if lo<=L(k)<=hi]
    f=lambda ks:(stroke_of(ks),sum(t>60 for k in ks for t in art[k])) if ks and sum(t>60 for k in ks for t in art[k]) else (float('nan'),0)
    a,b=f(s1),f(t1); print('len %d-%d'%(lo,hi),'SEAL n=%d %.3f (%d tok)'%(len(s1),*a),'TAB n=%d %.3f (%d tok)'%(len(t1),*b))
# standardized: reweight tablet bins to seal length distribution
import math
num=0;den=0
for lo,hi in bins:
    s1=[k for k in S if lo<=L(k)<=hi]; t1=[k for k in Tb if lo<=L(k)<=hi]
    w=sum(t>60 for k in s1 for t in art[k])
    if t1: num+=w*stroke_of(t1); den+=w
print('TAB stroke reweighted to SEAL length mix %.4f'%(num/den))
print('mean len SEAL %.2f TAB %.2f'%(sum(map(L,S))/len(S),sum(map(L,Tb))/len(Tb)))
print('---')
for site in ('Harappa','Mohenjo-daro'):
    ks=dedup([k for k in allk if meta[k][0]==site and meta[k][1] in('SEAL','TAB')])
    S1=[k for k in ks if meta[k][1]=='SEAL']; T1=[k for k in ks if meta[k][1]=='TAB']
    print(site,'site-level dedup seal %.4f tab %.4f'%(stroke_of(S1),stroke_of(T1)),len(S1),len(T1))
def perm(S,T,excl,N=2000,seed=2):
    ks=S+T; a=[(sum(t>60 and t not in excl for t in art[k]),sum(t>60 and t not in excl and mark.get(t)=='stroke' for t in art[k])) for k in ks]
    obs=stroke_of(S,excl)-stroke_of(T,excl); r=random.Random(seed); idx=list(range(len(ks))); n=len(S); ge=0
    for _ in range(N):
        r.shuffle(idx); s=idx[:n]; o=idx[n:]
        d=sum(a[i][1] for i in s)/max(1,sum(a[i][0] for i in s))-sum(a[i][1] for i in o)/max(1,sum(a[i][0] for i in o))
        ge+=abs(d)>=abs(obs)
    return obs,(ge+1)/(N+1)
print('drop10 all sites',perm(S,Tb,set(top)))
for site in ('Harappa','Mohenjo-daro'):
    print(site,'drop10',perm([k for k in S if meta[k][0]==site],[k for k in Tb if meta[k][0]==site],set(top)))
# share of stroke tokens in top10
st=lambda ks:[t for k in ks for t in art[k] if mark.get(t)=='stroke']
for nm,ks in (('SEAL',S),('TAB',Tb)):
    x=st(ks); print(nm,'stroke tokens',len(x),'in top10 %.3f'%(sum(t in top for t in x)/len(x)), 'distinct stroke signs',len(set(x)))
