import pickle,re,collections
exec(open('build.py').read().split("out={}")[0].replace("print(","(lambda *a:None)("))
def tok(l):
    l=re.sub(r'[#!?*⸢⸣_]','',l).lower()
    l=re.sub(r'\{([^}]*)\}',r' \1 ',l)
    return [t for t in re.split(r'[\s\-.:+]+',l) if t]
def base(l): return '[' in l or ']' in l or '...' in l or '$' in l or '<' in l
for name,xf in [('x_space',lambda l: re.search(r'(^|\s)x(\s|$)',l)),
                ('x_token',lambda l: 'x' in tok(l)),
                ('x_tokenX',lambda l: any(t in('x','X') for t in re.split(r'[\s\-.:+{}]+',l)))]:
    comp={}
    for p,d in texts.items():
        if not d['num']: continue
        if any(base(l) or xf(l) for l in d['num']): continue
        seq=[t for l in d['num'] for t in tok(l)]
        if seq: comp[p]=seq
    u={tuple(s) for s in comp.values() if 2<=len(s)<=13}
    print(name,len(comp),len(u))
# dup &P counts
import subprocess
dups=[l[1:8] for l in open('/home/claude/dl/cdli/cdliatf_unblocked.atf',encoding='utf-8',errors='replace') if l.startswith('&P')]
c=collections.Counter(dups); print('selected dups',[p for p in c if c[p]>1 and p in sel])
# texts whose num lines produce empty tokens or lines with only numbers
comp={}
for p,d in texts.items():
    if not d['num']: continue
    if any(base(l) or 'x' in tok(l) for l in d['num']): continue
    comp[p]=[t for l in d['num'] for t in tok(l)]
odd=[(p,d) for p,d in comp.items() if any(re.search(r"[^a-z0-9šŋḫṣṭŠĝḪ̀-ͯ₀-₉()|~@&%/,'ʾ]",t) for t in d)]
print(len(odd)); 
for p,d in odd[:10]: print(p,d)
