import csv,collections
R=list(csv.DictReader(open('/home/claude/indus-script/results/step3p/graffiti_variant_labels.csv')))
print('total',len(R),'valid',collections.Counter(r['valid'] for r in R))
V=[r for r in R if r['valid']=='Y']
occ=lambda L:sum(int(r['count']) for r in L)
def tab(f,L):
    c=collections.defaultdict(list)
    for r in L: c[r[f]].append(r)
    for k,l in sorted(c.items(),key=lambda t:-len(t[1])): print('  %-14s %4d variants  %5d occurrences'%(k or '(blank)',len(l),occ(l)))
print('kind');tab('kind',V)
AM=[r for r in V if r['kind'] in('added_mark','both')]
print('mark (added_mark+both, n=%d)'%len(AM));tab('mark',AM)
print('place');tab('place',AM)
print('attached');tab('attached',AM)
print('marks by number of distinct bases')
b=collections.defaultdict(set)
for r in AM: b[r['mark']].add(int(r['base']))
for k,s in sorted(b.items(),key=lambda t:-len(t[1])): print('  %-14s %2d bases: %s'%(k,len(s),sorted(s)))
print('top bases by valid variants')
c=collections.Counter(r['base'] for r in V)
for k,n in c.most_common(7): print('  base',k,n, 'added/both', sum(1 for r in AM if r['base']==k))
print('invalid:',[(r['sn'],r['note']) for r in R if r['valid']=='N'])
# place x mark crosstab for main marks
print('mark x place')
x=collections.Counter((r['mark'],r['place']) for r in AM)
for m in sorted(b): print('  ',m,{p:x[(m,p)] for p in ['top','bottom','left','right','inside','several'] if x[(m,p)]})
