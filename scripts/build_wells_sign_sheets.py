# build_wells_sign_sheets.py: extract Wells sign drawings from data/Keylist_Undeciphered_Indus.pdf
# (PLOS ONE S2, CC BY 4.0), pair them in order with the printed sign numbers, save sign_NNN.png and
# labelled contact sheets of 40 signs for transcription readers. Needs poppler (pdfimages, pdftotext).
import subprocess, re, os, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageOps
pdf = sys.argv[1] if len(sys.argv) > 1 else 'data/Keylist_Undeciphered_Indus.pdf'
out = sys.argv[2] if len(sys.argv) > 2 else 'data/wells_signs_hr'
os.makedirs(out, exist_ok=True); tmp = tempfile.mkdtemp()
subprocess.run(['pdfimages', '-png', pdf, f'{tmp}/img'], check=True)
nums = []
for p in range(1, 5):
    t = subprocess.run(['pdftotext', '-layout', '-f', str(p), '-l', str(p), pdf, '-'], capture_output=True, text=True).stdout
    for ln in t.splitlines():
        toks = ln.split()
        if toks and all(re.fullmatch(r'\d{3}', x) for x in toks): nums += toks
imgs = sorted(f for f in os.listdir(tmp) if f.startswith('img-'))
assert len(nums) == len(imgs), (len(nums), len(imgs))
font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
cell, per, cols = (150, 190), 40, 8; items = []
for n, f in zip(nums, imgs):
    im = Image.open(f'{tmp}/{f}').convert('L')
    if im.getpixel((0, 0)) < 128: im = ImageOps.invert(im)
    im.save(f'{out}/sign_{n}.png'); items.append((n, im))
for s in range(0, len(items), per):
    chunk = items[s:s + per]; rows = (len(chunk) + cols - 1) // cols
    sheet = Image.new('L', (cols * cell[0], rows * cell[1]), 255); d = ImageDraw.Draw(sheet)
    for i, (n, im) in enumerate(chunk):
        x = (i % cols) * cell[0]; y = (i // cols) * cell[1]; t = im.copy(); t.thumbnail((130, 140))
        sheet.paste(t, (x + (cell[0] - t.size[0]) // 2, y + 5 + (140 - t.size[1]) // 2))
        d.text((x + 50, y + 152), n, fill=0, font=font); d.rectangle((x, y, x + cell[0] - 1, y + cell[1] - 1), outline=180)
    sheet.save(f'{out}/sheet_{chunk[0][0]}_{chunk[-1][0]}.png')
print(len(items), 'signs')
