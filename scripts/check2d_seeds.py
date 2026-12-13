exec(open('metrics.py').read().split("rng=random.Random")[0])
for seed in (1,2,3,4,5):
    rng=random.Random(seed); show(f'seed {seed} seals matched x10',avg([metrics(match(seals,ind,rng),rng) for _ in range(10)]))
# alternative: first-occurrence dedupe variant data
for mode in ('first','last'):
    S=[list(s) for s in res[mode][1]]; rng=random.Random(9)
    show(f'{mode}-dup variant matched',avg([metrics(match(S,ind,rng),rng) for _ in range(10)]))
