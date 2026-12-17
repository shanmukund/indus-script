"""Page: every strict minimal-pair frame for the fish family, drawn in sign images, plus each fish
variant's most frequent neighbours (printed order; texts read right to left).
Usage: python3 -I build_fish_swaps_page.py <strict_220.json> <corpus.csv> <signs_hr_dir> <out.html> <neigh.json> [fish_split.json]
With fish_split.json, adds the checked plain-vs-marked company section (distinct segments).
"""
import base64, csv, io, json, os, sys
from collections import Counter, defaultdict
from PIL import Image
J, COR, SIG, OUT, NEI = sys.argv[1:6]
SPLIT = sys.argv[6] if len(sys.argv) > 6 else None
d = json.load(open(J))
segs = []
for r in csv.DictReader(open(COR)):
    seg = []
    for x in r['signs'].split('-') + ['000']:
        if x.isdigit() and x not in ('000', '999'):
            seg.append(int(x))
        else:
            if len(seg) >= 3:
                segs.append((r['id'], r['site'], tuple(seg)))
            seg = []
fish = sorted({f for fr in d['frames'] for f in fr['fillers']})
frames = []
for fr in d['frames']:
    pat = [None if p == '_' else int(p) for p in fr['frame'].split('-')]
    hits = defaultdict(list)
    for lid, site, t in segs:
        if len(t) != len(pat):
            continue
        k = pat.index(None)
        if all(a == b for i, (a, b) in enumerate(zip(pat, t)) if i != k) and t[k] in fr['fillers']:
            hits[t[k]].append(f'{lid} ({site})')
    frames.append(dict(pat=pat, fill=[dict(s=f, ids=hits[f]) for f in fr['fillers']]))
left, right, tok = defaultdict(Counter), defaultdict(Counter), Counter()
for _, _, t in segs:
    for i, x in enumerate(t):
        if x in fish:
            tok[x] += 1
            if i > 0: left[x][t[i - 1]] += 1
            if i < len(t) - 1: right[x][t[i + 1]] += 1
nei = {f: dict(tokens=tok[f], left=left[f].most_common(5), right=right[f].most_common(5)) for f in fish}
json.dump(nei, open(NEI, 'w'), indent=1)
need = {2, 220, 231, 233, 235, 240} | {x for fr in frames for x in fr['pat'] if x} | set(fish) | {x for v in nei.values() for k in ('left', 'right') for x, _ in v[k]}
imgs = {}
for n in need:
    p = os.path.join(SIG, 'sign_%03d.png' % n)
    if os.path.exists(p):
        im = Image.open(p).convert('L'); h = 60
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        b = io.BytesIO(); im.save(b, 'PNG'); imgs[n] = 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()
tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fish_swaps_template.html')).read()
html = tpl.replace('__FRAMES__', json.dumps(frames)).replace('__NEI__', json.dumps(nei)).replace('__IMGS__', json.dumps(imgs))
html = html.replace('{{frames}}', str(len(frames))).replace('{{null}}', str(d['null_mean']))
split = ''
if SPLIT:
    sp = [r for r in json.load(open(SPLIT)) if r['set'] == 'distinct segments'][0]
    def g(n): return '<img class="g" src="%s" alt="sign %d">' % (imgs[n], n) if n in imgs else str(n)
    def bars(k, label, note):
        a, b = sp[k]['plain'], sp[k]['marked']
        return ('<p class="m">%s <small>%s</small></p>' % (label, note) +
                '<div class="bar"><span>Plain fish</span><i class="bp" style="width:%.1f%%"></i><b>%d%%</b></div>' % (a * 100 / 0.5, round(a * 100)) +
                '<div class="bar"><span>Marked fish</span><i class="bm" style="width:%.1f%%"></i><b>%d%%</b></div>' % (b * 100 / 0.5, round(b * 100)))
    split = ('<h2>Marked fish keep the plain fish\'s company, but the numeral beside them changes</h2>'
             '<p style="color:var(--soft);max-width:72ch;margin:0 0 4px">Share of each fish that has the sign right beside it (either side). Identical texts counted once: %d plain-fish and %d marked-fish appearances. Checked independently, and the two splits still hold when each text counts as one unit.</p>' % (sp['P_tokens'], sp['M_tokens']) +
             '<div class="sp"><div class="who"><div>%s<small>Plain fish</small></div><div>%s%s%s%s<small>Marked fish</small></div><div>%s<small>Sign 2</small></div></div>' % (g(220), g(231), g(233), g(235), g(240), g(2)) +
             bars('N', 'Beside a numeral (other than sign 2)', 'p 0.0001') +
             bars('T', 'Beside sign 2', 'p 0.0003') +
             '<p class="m">Beside another fish of the family <small>no difference: 5% vs 4%, once the plain fish and the four marked fish are not counted as neighbours</small></p>'
             '<p class="m">Overall company <small>each marked fish (226, 231, 233, 235, 240) is closer to the plain fish in its neighbours than all 10 unrelated signs of similar frequency (family p about 0.0003). Fish 255 is not.</small></p>'
             '<p style="color:var(--soft);font-size:14px;margin:10px 0 0">This shows how the marked fish are used, not what the marks mean.</p></div>')
html = html.replace('{{split}}', split)
open(OUT, 'w').write(html)
print(len(frames), 'frames;', len(fish), 'fish variants;', len(imgs), 'images')
