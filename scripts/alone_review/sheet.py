import json,os,sys
from PIL import Image,ImageDraw
d=json.load(open('/home/claude/work_alone/fam.json')); D=json.load(open('/home/claude/work_alone/decisions.json'))
par={int(k):v for k,v in d['par'].items()}
known=set(par)|set(par.values())|set(d['lone'])
for r in D:
    if r[1] in ("join","fusion") and r[2]!="": par.setdefault(r[0],r[2])
def root(x):
    while x in par: x=par[x]
    return x
for r in D:
    for b in ([r[2]] if r[2]!='' else [])+[int(p) for p in r[4].split(';') if p]:
        assert b in known,(r[0],b)
HR='/home/claude/transcribe/signs_hr/sign_%03d.png'
low=Image.open('/mnt/user-data/uploads/43185237-image.png').crop((366,372,392,396))
def img(s,w,h):
    t=Image.new('RGB',(w,h),'white')
    if os.path.exists(HR%s): im=Image.open(HR%s).convert('RGB')
    elif s==148: im=low.convert('RGB').resize((low.width*4,low.height*4))
    else: return t
    im.thumbnail((w-8,h-8)); t.paste(im,((w-im.width)//2,(h-im.height)//2)); return t
W,H=90,100; cols=2; rowsper=(len(D)+1)//2
cellw=W*4+200
G=Image.new('RGB',(cellw*cols,rowsper*(H+4)+30),'white'); g=ImageDraw.Draw(G)
g.text((5,5),'Lone-sign review: sign | chosen base (and parts)   decision, mark, confidence, family root',fill='black')
for i,r in enumerate(D):
    s,dec,b,mark,parts,conf,note=r
    x=(i//rowsper)*cellw; y=30+(i%rowsper)*(H+4)
    G.paste(img(s,W,H),(x+40,y))
    g.text((x+2,y+40),str(s),fill='black')
    tgt=[int(p) for p in parts.split(';')] if parts else ([b] if b!='' and b!=s else [])
    for j,t in enumerate(tgt[:2]):
        G.paste(img(t,W,H),(x+40+W+10+j*(W+5),y)); g.text((x+40+W+12+j*(W+5),y+H-12),str(t),fill='blue')
    col={'join':'green','fusion':'purple','new_family':'orange','alone':'red'}[dec]
    tx=x+40+3*W+30
    g.text((tx,y+20),dec,fill=col); g.text((tx,y+36),mark or '-',fill='black'); g.text((tx,y+52),conf,fill='gray')
    if b!='': g.text((tx,y+68),'root %s'%(root(b) if dec!='new_family' else 'new %s'%b),fill='gray')
    g.line([(x,y+H+1),(x+cellw-10,y+H+1)],fill='#ddd')
G.save('/home/claude/work_alone/alone_review.png'); print(G.size)
