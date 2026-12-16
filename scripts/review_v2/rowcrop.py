# usage: rowcrop.py page id line out  -> crops text cell of that row using signcheck slots
import sys, json
sys.path.insert(0, '/home/claude/indus-script/scripts/signcheck')
import signcheck as sc, cv2
page=int(sys.argv[1]); pid=sys.argv[2]; line=sys.argv[3]; out=sys.argv[4]
man=json.load(open(sc.MANIFEST)); slots,info=sc.page_slots(page,man); ents=sc.load_rows()[page]
print('slots',len(slots),'ents',len(ents))
idx=[k for k,e in enumerate(ents) if e['id']==pid and e['line']==line][0]
s=slots[idx]; im=s['im']
c=im[max(0,s['wa']-4):s['wb']+4, s['tl']:s['tr']]
cv2.imwrite(out, cv2.resize(c,None,fx=6,fy=6,interpolation=cv2.INTER_CUBIC)); print(s['view'], s['wa'], s['wb'], s['tl'], s['tr'])
