import csv, collections
C=list(csv.DictReader(open('/home/claude/indus-script/data/corpus/fuls_corpus_v1.csv')))
def find(i,l):
    m=[r for r in C if r['id']==i and r['line']==l] or [r for r in C if r['id']==i and r['line_src']==l]
    assert len(m)==1,(i,l,len(m)); return m[0]
items=[r for r in csv.DictReader(open('/home/claude/corpus_check/review_B.csv')) if r['kind']=='805_806']
keep805={('603','1',2),('2887','1',8),('3313','1',3)}
lines=collections.OrderedDict()
for it in items:
    k=(it['id'],it['line']); lines.setdefault(k,[]).append(int(it['position']))
lines[('2361','1')]=[2]   # in corpus, missed by checker (slot count mismatch on p311)
out=[]
for (i,l),poss in lines.items():
    r=find(i,l); s=r['signs'].split('-'); new=list(s); notes=[]
    for p in poss:
        v='805' if (i,l,p) in keep805 else '806'
        if s[p-1]!=v: notes.append('pos %d %s->%s'%(p,s[p-1],v))
        else: notes.append('pos %d %s confirmed'%(p,v))
        new[p-1]=v
    why=('; '.join(notes)+'. ' + ('Fork is a fan of upright tines on a slanted bar (805 drawing).' if any((i,l,p) in keep805 for p in poss)
        else 'Fork is the hooked backward-E with tines turned sideways (806 drawing), matched at book scale; no outer ticks, not 803/804.'))
    out.append(dict(page=r['book_page'],id=i,line=r['line'],line_src=r['line_src'],old_signs=r['signs'],new_signs='-'.join(new),
                    changed=int(new!=s),confidence='high',reason=why))
man=[
 ('386','2','400-617-829','high','617 confirmed: two side-by-side 3x5 grids match the 617 drawing.'),
 ('498','1','125-700-33','medium','Figure arm runs into the D stroke with no gap (0 px; row of dark pixels 19-98 grey from arm to D vertical); arm touching D = 125, which includes the D with diagonal. Low-res screenshot.'),
 ('3000','1','423-3-1-900-740-690-435-255','high','First glyph has twigs up-left and diagonals in base cells = 423. Not the same glyph as 3741 (book prints different forms).'),
 ('3741','1','424-3-1-900-740-690-435-255','high','First glyph is four plain uprights on a plain celled base, no twigs = 424 (low-res list). Differs from 3000 glyph.'),
 ('3074','1','740-760-175-176-220-415-798-2-299-530-820','high','Chevron: 2 top lines (one narrow closed loop) and 4 legs, 2 from each vertex = 299. 297 has 3 top lines; 300-303 also 3 top lines or other leg counts.'),
 ('5334','1','740-910-2-000','high','910 has its own tick at each corner; right of its top-right tick are two more short strokes = 2. In 3196 only one extra stroke = 1.'),
 ('3196','1','740-910-1-740-621','high','Comparison row: one extra short stroke beside 910 top-right tick = 910-1 confirmed.'),
 ('319','1','400-255-400-165-900-1','medium','Plain arc with a separate short stroke at top right (about 6 px gap); no single sign in 899-933 has a detached tick, so 900-1. Low-res screenshot.'),
 ('505','1','400-740-405-590-235-806','medium','Oval fork matches known 806 examples (and not 805) when those are reduced to the same resolution. Low-res screenshot.'),
 ('40','1','426-3-60-692','medium','Four Y-topped uprights on a single row of 3 cells; cell interiors are pure white (248-255), no diagonals, so 426 not 428. Low-res screenshot.'),
]
for i,l,new,conf,why in man:
    r=find(i,l)
    out.append(dict(page=r['book_page'],id=i,line=r['line'],line_src=r['line_src'],old_signs=r['signs'],new_signs=new,
                    changed=int(new!=r['signs']),confidence=conf,reason=why))
    assert len(new.split('-'))==len(r['signs'].split('-')) or i=='498'
cols=['page','id','line','line_src','old_signs','new_signs','changed','confidence','reason']
w=csv.DictWriter(open('/home/claude/corpus_check/decisions_B.csv','w',newline=''),fieldnames=cols); w.writeheader(); w.writerows(out)
print(len(out),'lines;',sum(o['changed'] for o in out),'changed;',sum(o['confidence']!='high' for o in out),'not high')
# counts before/after over pages>=101 plus manual
def cnt(key):
    c=collections.Counter()
    for o in out:
        for x in o[key].split('-'):
            if x in ('803','804','805','806'): c[x]+=1
    return dict(c)
print('before',cnt('old_signs'),'after',cnt('new_signs'))
