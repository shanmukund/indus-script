import sys, csv, json, glob, os
sys.path.insert(0, '/home/claude/indus-script/scripts/signcheck')
import cv2, numpy as np
items = [r for r in csv.DictReader(open('/home/claude/corpus_check/review_B.csv')) if r['kind']=='805_806']
res = {}
for r in csv.DictReader(open('/home/claude/corpus_check/out/results_all.csv')):
    if r['reading']=='signs': res[(r['page'],r['id'],r['line'],r['position'])] = r
tiles=[]
for it in items:
    fn = 'crops/%s_%s_%s_%s.png' % (it['page'], it['id'], it['line'], it['position'])
    if not os.path.exists(fn): print('nocrop',fn); continue
    c = cv2.imread(fn)
    rr = res[(it['page'],it['id'],it['line'],it['position'])]
    x=(int(rr['x'])+1)*5; w=int(rr['width'])*5
    a=max(0,x-90); b=min(c.shape[1],x+w+90)
    t=c[:,a:b]
    t=cv2.resize(t,None,fx=1.3,fy=1.3)
    t=cv2.copyMakeBorder(t,40,10,10,10,cv2.BORDER_CONSTANT,value=(255,255,255))
    cv2.putText(t,'%s/%s L%s p%s %s'%(it['page'],it['id'],it['line'],it['position'],it['current']),(5,28),cv2.FONT_HERSHEY_SIMPLEX,0.8,(200,0,0),2)
    tiles.append(t)
W=420;H=max(t.shape[0] for t in tiles)
def fit(t):
    t=t[:, :W] 
    return cv2.copyMakeBorder(t,0,H-t.shape[0],0,W-t.shape[1],cv2.BORDER_CONSTANT,value=(255,255,255))
tiles=[fit(t) for t in tiles]
n=4; per=12
for s in range(0,len(tiles),per):
    grp=tiles[s:s+per]
    while len(grp)%n: grp.append(np.full_like(tiles[0],255))
    rows=[np.hstack(grp[i:i+n]) for i in range(0,len(grp),n)]
    cv2.imwrite('sheet_%02d.png'%(s//per),np.vstack(rows))
print(len(tiles), H)
