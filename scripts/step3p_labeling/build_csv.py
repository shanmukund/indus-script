import csv,glob,collections,sys
IDX='/home/claude/indus-script/data/tn_graffiti_raw/base_variant_index.csv'
OUT='/home/claude/indus-script/results/step3p/graffiti_variant_labels.csv'
rows=[r for r in csv.DictReader(open(IDX)) if r['type']=='Variant']
key={r['sn'].rstrip('.'):r for r in rows}
MARKS={'tick_inside','ticks_inside','tick_outside','ticks_around','cap','crossing','inner_bar','loop','branch','held_object','enclosure','doubled','other'}
PLACES={'top','bottom','left','right','inside','several'}
KIND={'A':'added_mark','F':'form_variant','B':'both'}
lab={}
for f in sorted(glob.glob('/home/claude/work_gfam/labels_*.txt')):
    for ln in open(f):
        ln=ln.rstrip('\n')
        if not ln.strip(): continue
        sn,v,k,m,p,a,note=ln.split('|')
        assert sn not in lab, ('dup',sn); assert sn in key, ('unknown',sn)
        assert v in 'YN' and k in KIND, ln
        if v=='N': k=''; m=p=a=''
        elif k in 'AB': assert m in MARKS and p in PLACES and a in ('Y','N'), ln
        else: assert m==p==a=='', ln
        lab[sn]=dict(valid=v,kind=KIND.get(k,''),mark=m,place=p,attached=a,note=note.strip())
missing=set(key)-set(lab); assert not missing, missing
with open(OUT,'w',newline='') as fh:
    w=csv.writer(fh); w.writerow(['sn','base','img','count','valid','kind','mark','place','attached','note'])
    for r in rows:
        L=lab[r['sn'].rstrip('.')]
        w.writerow([r['sn'],r['base'],r['img'],r['count'],L['valid'],L['kind'],L['mark'],L['place'],L['attached'],L['note']])
print('rows written',len(rows),'labelled',len(lab))
