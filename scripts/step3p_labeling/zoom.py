import csv,sys
from PIL import Image,ImageOps,ImageDraw
r={x['sn'].rstrip('.'):x for x in csv.DictReader(open('/home/claude/indus-script/data/tn_graffiti_raw/base_variant_index.csv'))}
ss=sys.argv[1:]
o=Image.new('L',(300*len(ss),320),255);d=ImageDraw.Draw(o)
for i,s in enumerate(ss):
    o.paste(ImageOps.invert(Image.open('/home/claude/indus-script/data/tn_graffiti_img/%s.png'%r[s]['img']).getchannel('A')).resize((300,300)),(300*i,20));d.text((300*i+5,3),s,fill=0)
o.save('z.png')
