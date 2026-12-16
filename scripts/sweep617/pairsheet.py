import json
from PIL import Image, ImageDraw
R = json.load(open('/home/claude/work_sweep617/raw.json'))
items = []
for e in R:
    fd = next((f for f in e['found'] if f['pairs']), None)
    if not fd: continue
    # pair in the correct table row = the top-most pair in the cell (merged cells hold the next row below)
    pr = sorted(fd['pairs'], key=lambda p: p['box'][1])[0]
    x0, y0, x1, y1 = pr['box']
    items.append(('%s/%s' % (e['book_page'], e['id']), fd['file'], (x0 - 2, y0 - 2, x1 + 2, y1 + 2)))
items.append(('control 158/1064 single 615', '/home/claude/transcribe/crops101/p158_v3.png', (651, 281, 674, 315)))
S = 7
tiles = []
for lab, f, box in items:
    c = Image.open(f).convert('L').crop(box)
    c = c.resize((c.width * S, c.height * S), Image.NEAREST)
    t = Image.new('L', (c.width + 10, c.height + 18), 255); t.paste(c, (5, 16))
    ImageDraw.Draw(t).text((5, 2), lab, fill=0); tiles.append(t)
cols = 6
for k in range(0, len(tiles), 18):
    grp = tiles[k:k + 18]
    tw = max(t.width for t in grp); th = max(t.height for t in grp)
    rows = (len(grp) + cols - 1) // cols
    sh = Image.new('L', (cols * tw, rows * th), 180)
    for i, t in enumerate(grp):
        sh.paste(t, ((i % cols) * tw, (i // cols) * th))
    sh.save('/home/claude/work_sweep617/pairs_%d.png' % (k // 18)); print(sh.size)
json.dump(items, open('/home/claude/work_sweep617/pair_boxes.json', 'w'))
