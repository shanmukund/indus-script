exec(open('chk.py').read().split('rng=random.Random')[0])
rng=random.Random(7)
ind=load(D+'/25_Undeciphered(Indus).csv')
from collections import Counter
print(Counter(s[-1] for s in ind).most_common(3), len(ind))
sub=[s for s in ind if s[-1]!='740'];print('no-740',len(sub),metrics(sub,rng))
for f in ['05_English','06_Finnish']:
    S=load(f'{D}/{f}.csv');pen=Counter(s[-2] for s in S[:1700]);print(f,len(pen),sum(1 for v in pen.values() if v>=2))
