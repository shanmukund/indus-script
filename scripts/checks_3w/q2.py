import numpy as np
from scipy.stats import binom
C={'raw':{220:[0,0,0,0,0,5],740:[5,5,1,8,2,9,3],90:[10,0,1,2,0]},
   'subsampled':{220:[0,0,0,0,0,6],740:[6,4,1,8,2,8,3],90:[10,1,0,3,0]},
   'debiased':{220:[0,0,0,0,0,6],740:[5,5,1,8,2,9,3],90:[10,1,0,3,0]}}
def pmf(n):
    p=np.array([1.0])
    for _ in range(n): p=np.convolve(p,np.ones(11)/11)
    return p
for lab,d in C.items():
    for f,c in d.items():
        s=sum(c); P=pmf(len(c)); lo=P[:s+1].sum(); 
        # two-sided: sum of probs <= prob of observed deviation from mean
        mu=5*len(c); two=P[np.abs(np.arange(len(P))-mu)>=abs(s-mu)-1e-9].sum()
        print(lab,f,c,'sum',s,'/',10*len(c),'exact one-sided(closer) p=%.2g'%lo,'two-sided p=%.2g'%two,'naive binom p=%.2g'%binom.cdf(s,10*len(c),.5))
# fish excluding 255, and fish 4 marked fish only
for c in ([0,0,0,0,0],[0,0,0,0]):
    P=pmf(len(c)); print('fish subset',c,'p=%.2g'%P[:1].sum())
