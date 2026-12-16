import csv,sys
from PIL import Image,ImageDraw,ImageOps
rows=list(csv.DictReader(open('/home/claude/indus-script/data/tn_graffiti_raw/base_variant_index.csv')))
IMG='/home/claude/indus-script/data/tn_graffiti_img/%s.png'
fam={}
for r in rows: fam.setdefault(r['base'],[]).append(r)
C=8;T=150
def load(i):
    im=Image.open(IMG%i).convert('RGBA')
    g=ImageOps.invert(im.getchannel('A'))
    return g.resize((T,T))
for b,lst in fam.items():
    lst=[x for x in lst if x['type']=='Base']+[x for x in lst if x['type']!='Base']
    for page in range(0,len(lst),40):
        chunk=lst[page:page+40]
        n=len(chunk); R=(n+C-1)//C
        sh=Image.new('L',(C*(T+6),R*(T+22)),255); d=ImageDraw.Draw(sh)
        for k,x in enumerate(chunk):
            X=(k%C)*(T+6);Y=(k//C)*(T+22)
            sh.paste(load(x['img']),(X,Y+20))
            d.text((X+2,Y+3),('BASE ' if x['type']=='Base' else '')+x['sn']+' n='+x['count'],fill=0)
            d.rectangle([X,Y+20,X+T,Y+20+T],outline=160)
        sh.save('/home/claude/work_gfam/sheets/b%s_%d.png'%(b.zfill(2),page//40))
