"""Figure for step 2a: glyphs of the top context-matched sign pairs, cropped from Wells's sign key.
Usage: python3 step2a_figure.py <Keylist pdf> <output png>"""
import sys, pdfplumber, pypdfium2 as p
from PIL import Image, ImageDraw, ImageFont
key, dst = sys.argv[1], sys.argv[2]
want = ['817','861','705','706','390','405','752','760','90','679','400']
S = 4
pdf = pdfplumber.open(key); doc = p.PdfDocument(key); crops = {}
for i, pg in enumerate(pdf.pages):
    img = None
    for w in pg.extract_words():
        t = w['text'].lstrip('0')
        if t in want and t not in crops and len(w['text']) == 3 and w['bottom'] - w['top'] >= 7:
            img = img or doc[i].render(scale=S).to_pil()
            cx = (w['x0'] + w['x1']) / 2
            crops[t] = img.crop((int((cx-20)*S), int((w['top']-26)*S), int((cx+20)*S), int((w['top']-1)*S)))
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 32)
B = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 36)
# scores: similarity_without_edges from results/step2a/variant_candidates.csv
rows = [("Same shape, same slot: likely one sign drawn two ways",
         [('817','861',0.99),('705','706',0.96),('390','405',0.91),('752','760',0.95)]),
        ("Different shapes, same slot: a grammatical class, not variants",
         [('90','679',0.97),('400','679',0.96)])]
cw, ch = crops['817'].size
out = Image.new('RGB', (1600, 40 + len(rows)*(65+ch+75) + 50), 'white'); d = ImageDraw.Draw(out); y = 30
for title, prs in rows:
    d.text((40, y), title, font=B, fill=(30,30,30)); y += 65; x = 40
    for a, b, sim in prs:
        out.paste(crops[a], (x, y)); out.paste(crops[b], (x+cw+10, y))
        d.text((x, y+ch+5), f"{a} / {b}  {sim:.2f}", font=F, fill=(180,40,40)); x += 2*cw + 50
    y += ch + 75
d.text((40, y-10), "Red number: context match, 0 to 1 (neighbor signs, text edges excluded). Typical pair: 0.08", font=F, fill=(90,90,90))
out.save(dst)
