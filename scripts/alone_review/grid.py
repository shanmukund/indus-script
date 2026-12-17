import sys,os,json
from PIL import Image,ImageDraw,ImageFont
HR='/home/claude/transcribe/signs_hr/sign_%03d.png'
def tile(s,h=110,w=90):
    t=Image.new('RGB',(w,h+18),'white'); d=ImageDraw.Draw(t)
    p=HR%s
    if os.path.exists(p):
        im=Image.open(p).convert('RGB'); im.thumbnail((w-6,h-6)); t.paste(im,((w-im.width)//2,(h-im.height)//2))
    else: d.text((10,40),'no hr',fill='red')
    d.text((4,h+2),str(s),fill='black'); d.rectangle([0,0,w-1,h+17],outline='#ccc')
    return t
def grid(rows,out,w=90,h=110):
    # rows: list of (label, [signs])
    W=max(len(r[1]) for r in rows)*w+60; H=len(rows)*(h+18)
    G=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(G)
    for i,(lab,ss) in enumerate(rows):
        d.text((2,i*(h+18)+40),str(lab),fill='blue')
        for j,s in enumerate(ss): G.paste(tile(s,h,w),(60+j*w,i*(h+18)))
    G.save(out)
if __name__=='__main__':
    rows=json.loads(sys.argv[1]); grid(rows,sys.argv[2])
