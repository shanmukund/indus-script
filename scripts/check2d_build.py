import csv, re, sys, pickle, collections
csv.field_size_limit(sys.maxsize)
PER=("ED IIIa","ED IIIb","Old Akkadian","Lagash II","Ur III","Early Old Babylonian")
sel={}
with open('/home/claude/dl/cdli/cdli_cat.csv',newline='',encoding='utf-8') as f:
    for r in csv.DictReader(f):
        ot=(r['object_type'] or '').strip().lower()
        if 'seal' in ot and ot!='sealing' and (r['period'] or '').startswith(PER):
            try: sel["P%06d"%int(r['id_text'])]=r['period']
            except: pass
print('selected',len(sel))
numre=re.compile(r"^\d+[a-z]*'*\.\s*(.*)$")
texts={}; cur=None
with open('/home/claude/dl/cdli/cdliatf_unblocked.atf',encoding='utf-8',errors='replace') as f:
    for line in f:
        line=line.rstrip('\n')
        if line.startswith('&P'):
            cur=line[1:8]; 
            if cur in sel: texts[cur]={'num':[],'all':[]}
            else: cur=None
            continue
        if cur is None: continue
        texts[cur]['all'].append(line)
        m=numre.match(line.strip())
        if m: texts[cur]['num'].append(m.group(1))
print('selected with ATF',len(texts))
def bad(l): return ('[' in l or ']' in l or '...' in l or re.search(r'(^|\s)x(\s|$)',l) or '$' in l or '<' in l)
def tok(l):
    l=re.sub(r'[#!?*⸢⸣_]','',l).lower()
    l=re.sub(r'\{([^}]*)\}',r' \1 ',l)
    return [t for t in re.split(r'[\s\-.:+]+',l) if t]
out={}
for variant in ('numonly','dollarlines'):
    comp={}
    for p,d in texts.items():
        if not d['num']: continue
        if any(bad(l) for l in d['num']): continue
        if variant=='dollarlines' and any(l.strip().startswith('$') for l in d['all']): continue
        seq=[t for l in d['num'] for t in tok(l)]
        if seq: comp[p]=seq
    u={tuple(s) for s in comp.values() if 2<=len(s)<=13}
    print(variant,'complete',len(comp),'unique2-13',len(u))
    out[variant]=(comp,sorted(u))
per=collections.Counter(sel[p] .split()[0:2][0] for p in out['numonly'][0])
print(collections.Counter(sel[p] for p in out['numonly'][0]).most_common(10))
pickle.dump((out,sel),open('/home/claude/check2d/seals.pkl','wb'))
