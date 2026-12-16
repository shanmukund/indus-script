import csv, os, cv2, numpy as np
items = [r for r in csv.DictReader(open('/home/claude/corpus_check/review_B.csv')) if r['kind']=='805_806']
res = {}
for r in csv.DictReader(open('/home/claude/corpus_check/out/results_all.csv')):
    if r['reading']=='signs': res[(r['page'],r['id'],r['line'],r['position'])] = r
def lab(t,s):
    t=cv2.copyMakeBorder(t,34,6,6,6,cv2.BORDER_CONSTANT,value=(255,255,255))
    cv2.putText(t,s,(4,24),cv2.FONT_HERSHEY_SIMPLEX,0.6,(200,0,0),2); return t
S=260
def norm(t):
    h,w=t.shape[:2]; f=S/max(h,w); t=cv2.resize(t,(int(w*f),int(h*f)),interpolation=cv2.INTER_CUBIC)
    return cv2.copyMakeBorder(t,0,S-t.shape[0],0,S-t.shape[1],cv2.BORDER_CONSTANT,value=(255,255,255))
refs=[]
for n in (803,804,805,806):
    r=cv2.imread('/home/claude/transcribe/signs_hr/sign_%03d.png'%n)
    r=cv2.resize(r,None,fx=0.12,fy=0.12,interpolation=cv2.INTER_AREA)  # book scale ~
    refs.append(lab(norm(r),'REF %d'%n))
tiles=[]; keys=[]
for it in items:
    fn = 'crops/%s_%s_%s_%s.png' % (it['page'], it['id'], it['line'], it['position'])
    c=cv2.imread(fn,0)[:-12]; rr=res[(it['page'],it['id'],it['line'],it['position'])]
    x=(int(rr['x'])+1)*5; w=int(rr['width'])*5
    seg=c[:, max(0,x-10):x+w+10]
    ys=np.where((seg<128).sum(1)>2)[0]
    seg=seg[max(0,ys[0]-8):ys[-1]+8] if len(ys) else seg
    seg=cv2.cvtColor(seg,cv2.COLOR_GRAY2BGR)
    tiles.append(lab(norm(seg),'%d %s/%s L%s p%s %s'%(len(tiles),it['page'],it['id'],it['line'],it['position'],it['current'])))
per=16
for s in range(0,len(tiles),per):
    grp=refs+tiles[s:s+per]
    while len(grp)%5: grp.append(np.full_like(refs[0],255))
    cv2.imwrite('z_%02d.png'%(s//per),np.vstack([np.hstack(grp[i:i+5]) for i in range(0,len(grp),5)]))
