import csv
C=list(csv.DictReader(open('/home/claude/indus-script/data/corpus/fuls_corpus_v1.csv')))
items=[r for r in csv.DictReader(open('/home/claude/corpus_check/review_B.csv')) if r['kind']=='805_806']
def find(i,l):
    m=[r for r in C if r['id']==i and r['line']==l]
    if not m: m=[r for r in C if r['id']==i and r['line_src']==l]
    return m
bad=0
for it in items:
    m=find(it['id'],it['line'])
    if len(m)!=1: print('match',it['id'],it['line'],len(m),[ (x['book_page'],x['line'],x['line_src']) for x in m]); bad+=1; continue
    s=m[0]['signs'].split('-'); p=int(it['position'])
    if p>len(s) or s[p-1]!=it['current']: print('pos',it['page'],it['id'],it['line'],p,it['current'],m[0]['signs'],m[0]['book_page'])
# all 803-806 in corpus by page range
import collections
cnt=collections.Counter(); occ=set()
for r in C:
    for k,x in enumerate(r['signs'].split('-')):
        if x in ('803','804','805','806'):
            cnt[(x, int(r['book_page'])>=101)]+=1
            if int(r['book_page'])>=101 and x in('805','806'): occ.add((r['id'],r['line'],k+1))
print(sorted(cnt.items()))
its=set((i['id'],i['line'],int(i['position'])) for i in items)
print('corpus 805/806 occ >=101 not in review:', sorted(occ-its))
print('review not in corpus occ:', sorted(its-occ))
