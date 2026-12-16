import sys; sys.argv=['x','filter_then_last']
exec(open('/home/claude/work_check3q/check.py').read().split("if __name__")[0])
ip=[(b,m) for s,b,m in indus_pairs]; gpp=[(b,m) for _,b,m,c,p in gp]
for nm,p in (('Indus distinct',ip),('Graffiti distinct',gpp)):
    q=list(dict.fromkeys(p)); r=stats(q,[0]*len(q),1,nperm=5000)
    print(nm,{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items() if k!='usage_share_marked'})
