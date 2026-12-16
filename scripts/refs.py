import sys, cv2, numpy as np, os
nums=[int(x) for x in sys.argv[2:]]; out=sys.argv[1]
tiles=[]
for n in nums:
    p='/home/claude/transcribe/signs_hr/sign_%03d.png'%n
    if not os.path.exists(p): continue
    r=cv2.imread(p); r=cv2.resize(r,(int(r.shape[1]*200/r.shape[0]),200))
    r=cv2.copyMakeBorder(r,30,5,5,15,cv2.BORDER_CONSTANT,value=(255,255,255))
    cv2.putText(r,str(n),(5,22),cv2.FONT_HERSHEY_SIMPLEX,0.7,(200,0,0),2); tiles.append(r)
rows=[];cur=[];w=0
for t in tiles:
    if w+t.shape[1]>1600 and cur: rows.append(cur);cur=[];w=0
    cur.append(t); w+=t.shape[1]
rows.append(cur)
W=max(sum(t.shape[1] for t in r) for r in rows)
im=np.vstack([cv2.copyMakeBorder(np.hstack(r),0,0,0,W-sum(t.shape[1] for t in r),cv2.BORDER_CONSTANT,value=(255,255,255)) for r in rows])
cv2.imwrite(out,im); print([n for n in nums if os.path.exists('/home/claude/transcribe/signs_hr/sign_%03d.png'%n)])
