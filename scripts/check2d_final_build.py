import csv,re,sys,pickle
csv.field_size_limit(sys.maxsize)
PER=("ED IIIa","ED IIIb","Old Akkadian","Lagash II","Ur III","Early Old Babylonian")
sel={}
with open('/home/claude/dl/cdli/cdli_cat.csv',newline='',encoding='utf-8') as f:
    for r in csv.DictReader(f):
        ot=(r['object_type'] or '').strip().lower()
        if 'seal' in ot and ot!='sealing' and (r['period'] or '').startswith(PER):
            sel["P%06d"%int(r['id_text'])]=r['period']
numre=re.compile(r"^\d+[a-z]*'*\.\s*(.*)$")
def tok(l):
    l=re.sub(r'[#!?*⸢⸣_]','',l).lower(); l=re.sub(r'\{([^}]*)\}',r' \1 ',l)
    return [t for t in re.split(r'[\s\-.:+]+',l) if t]
def bad(l): return '[' in l or ']' in l or '...' in l or '$' in l or '<' in l or 'x' in tok(l)
res={}
for mode in ('first','last','concat'):
    texts={};cur=None;seen=set()
    for line in open('/home/claude/dl/cdli/cdliatf_unblocked.atf',encoding='utf-8',errors='replace'):
        if line.startswith('&P'):
            p=line[1:8]; cur=None
            if p in sel:
                if p in texts:
                    if mode=='first': continue
                    if mode=='last': texts[p]=[]
                else: texts[p]=[]
                cur=p
            continue
        if cur:
            m=numre.match(line.strip())
            if m: texts[cur].append(m.group(1))
    comp={p:[t for l in L for t in tok(l)] for p,L in texts.items() if L and not any(bad(l) for l in L)}
    comp={p:s for p,s in comp.items() if s}
    u=sorted({tuple(s) for s in comp.values() if 2<=len(s)<=13})
    print(mode,len(sel),len(comp),len(u)); res[mode]=(comp,u)
pickle.dump((res,sel),open('seals2.pkl','wb'))
