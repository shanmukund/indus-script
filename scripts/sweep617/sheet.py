import json
from PIL import Image, ImageDraw
R = json.load(open('/home/claude/work_sweep617/raw.json'))
tiles = []
for e in R:
    if not e['found']:
        continue
    # pick the cell that holds a pair (first file)
    fd = next((f for f in e['found'] if f['pairs']), e['found'][0])
    x0, y0, x1, y1 = [int(float(v)) for v in fd['cell']]
    im = Image.open(fd['file']).convert('L')
    idc = im.crop((x0 - 290 if x0 > 400 else 140, y0, x0 - 230 if x0 > 400 else 200, y1))  # ID column
    cell = im.crop((x0, y0, x1, y1))
    s = 3
    w = idc.width * s + cell.width * s + 10
    t = Image.new('L', (w, cell.height * s + 20), 255)
    t.paste(idc.resize((idc.width * s, idc.height * s), Image.NEAREST), (0, 20))
    t.paste(cell.resize((cell.width * s, cell.height * s), Image.NEAREST), (idc.width * s + 10, 20))
    ImageDraw.Draw(t).text((2, 2), '%s id %s line %s  %s' % (e['book_page'], e['id'], e['line'], fd['file'].split('/')[-1]), fill=0)
    tiles.append(t)
for k in range(0, len(tiles), 6):
    grp = tiles[k:k + 6]
    W = max(t.width for t in grp); H = sum(t.height + 6 for t in grp)
    S = Image.new('L', (W, H), 200); y = 0
    for t in grp:
        S.paste(t, (0, y)); y += t.height + 6
    S.save('/home/claude/work_sweep617/sheet_%d.png' % (k // 6))
    print('sheet_%d.png' % (k // 6), S.size)
