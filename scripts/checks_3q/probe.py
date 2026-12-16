import sys; sys.argv=['x','filter_then_last']
exec(open('/home/claude/work_check3q/check.py').read().split("if __name__")[0])
import collections, random, numpy as np
ip=[(b,m) for s,b,m in indus_pairs]; gpp=[(b,m) for _,b,m,c,p in gp]
for nm,p in (('Indus',ip),('Graffiti',gpp)):
    c=collections.Counter(p); dup=sum(v for v in c.values() if v>1)
    print(nm,'pairs',len(p),'distinct (base,mark)',len(c),'rows in repeated (base,mark)',dup)
    bm=collections.defaultdict(list)
    for b,m in p: bm[b].append(m)
    print('  pairs per base: mean %.2f max %d'%(np.mean([len(v) for v in bm.values()]),max(len(v) for v in bm.values())), 'top bases', sorted(((len(v),b) for b,v in bm.items()),reverse=True)[:5])
    print('  mark counts', collections.Counter(m for _,m in p).most_common())
print('graffiti sn unique', len(set(x[0] for x in gp))==len(gp))
print('graffiti kind of doubled', collections.Counter(r['kind'] for r in g if r['mark']=='doubled'))
# index coverage
idx=list(csv.DictReader(open(ROOT+'data/tn_graffiti_raw/base_variant_index.csv')))
print('index rows',len(idx),collections.Counter(r['type'] for r in idx), 'bases',len(set(r['base'] for r in idx)))
lab={r['sn']:r for r in csv.DictReader(open(ROOT+'results/step3p/graffiti_variant_labels.csv'))}
mis=[r for r in g if r['sn'] not in {i['sn'] for i in idx}]; print('label rows not in index',len(mis))
cnt_mis=[(r['sn'],r['count'],[i['count'] for i in idx if i['sn']==r['sn']]) for r in g if [i['count'] for i in idx if i['sn']==r['sn']]!=[r['count']]]
print('count mismatches label vs index',cnt_mis[:5],len(cnt_mis))
# indus: marked signs that are also bases of other pairs (double counting in usage)?
signs=set(s for s,b,m in indus_pairs); bases=set(b for s,b,m in indus_pairs)
print('indus marked signs that are also bases', len(signs&bases), 'tokens of those', sum(tok[s] for s in signs&bases))
print('indus marked signs with 0 tokens', sum(1 for s in signs if tok[s]==0))
print('indus distinct sign types >60 in corpus', len(tok), 'graffiti index base count',len(set(r['base'] for r in idx)))
# indus share split by signs carrying branch/doubled
