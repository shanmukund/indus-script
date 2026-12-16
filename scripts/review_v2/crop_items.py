import sys, csv, json
sys.path.insert(0, '/home/claude/indus-script/scripts/signcheck')
import signcheck as sc
import cv2, numpy as np
man = json.load(open(sc.MANIFEST))
items = [r for r in csv.DictReader(open('/home/claude/corpus_check/review_B.csv')) if r['kind']=='805_806']
res = {}
for r in csv.DictReader(open('/home/claude/corpus_check/out/results_all.csv')):
    if r['reading']=='signs': res[(r['page'],r['id'],r['line'],r['position'])] = r
byp = sc.load_rows()
pages = sorted(set(int(i['page']) for i in items))
out = []
for p in pages:
    slots, info = sc.page_slots(p, man)
    ents = byp[p]
    for it in [i for i in items if int(i['page'])==p]:
        idx = [k for k,e in enumerate(ents) if e['id']==it['id'] and e['line']==it['line']]
        if not idx or idx[0] >= len(slots): print('MISS', it); continue
        s = slots[idx[0]]; im = s['im']
        a, b = max(0, s['wa']-4), min(im.shape[0], s['wb']+4)
        c = im[a:b, s['tl']:s['tr']]
        c = cv2.resize(c, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)
        c = cv2.cvtColor(c, cv2.COLOR_GRAY2BGR)
        rr = res.get((it['page'],it['id'],it['line'],it['position']))
        if rr:
            x = int(rr['x'])+1; w = int(rr['width'])
            cv2.rectangle(c, (x*5, c.shape[0]-8), ((x+w)*5, c.shape[0]-2), (0,0,255), -1)
        fn = '/home/claude/work_revB/crops/%s_%s_%s_%s.png' % (it['page'], it['id'], it['line'], it['position'])
        cv2.imwrite(fn, c); out.append(fn)
print(len(out))
