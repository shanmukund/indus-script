exec(open('chk.py').read().split("for name,sl in")[0])
PM=P|M
def toks2(segl):
    out=[]
    for si,s in enumerate(segl):
        for i,x in enumerate(s):
            if x in PM:
                nb=[s[j] for j in (i-1,i+1) if 0<=j<len(s)]
                out.append((si,1 if x in P else 0,0,0,0,any(y in FISH and y not in PM for y in nb), any(y==220 for y in nb), any(y in M for y in nb)))
    return out
for name,sl in (('all',segs),('distinct',list(dict.fromkeys(segs)))):
    t=toks2(sl)
    for k,lab in ((5,'F_outside_P_and_M'),(6,'nb_is_220'),(7,'nb_in_M')):
        pa,pb,p=tokperm(t,k); cp=clusterperm(t,k); sg=segtoggle(t,k)
        print(name,lab,f'token P {pa:.3f} M {pb:.3f} p {p:.4f} | segmean P {cp[0]:.3f} M {cp[1]:.3f} p {cp[2]:.4f} | pure diff {sg[0]:+.3f} p {sg[1]:.4f}')
