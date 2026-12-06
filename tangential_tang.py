import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def scan(nq=10):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nq:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.45 or max(gaps)>3.2: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    names=list(quadlist[0].keys())
    # circles through Q and two touchpoints/seeds — test tangency with incircle (center I=origin radius 1)
    def circle_through(seeds,n1,n2,n3):
        return circle3(seeds[n1],seeds[n2],seeds[n3])
    hits=[]
    combos=[]
    for s1,s2 in combinations([n for n in names if n!='Q'],2):
        combos.append(('Q',s1,s2))
    def tangent_incircle(ctr,r):
        # distance between centers vs r±1 — tangent to unit circle internally/externally
        d=np.linalg.norm(ctr)
        return min(abs(d-abs(r-1)),abs(d-(r+1)))/max(r,1e-9)
    for c in combos:
        devs=[]
        ok=True
        for qi in range(nq):
            seeds=quadlist[qi]
            ctr,r=circle_through(seeds,*c)
            if ctr is None or r<1e-9: ok=False;break
            devs.append(tangent_incircle(ctr,r))
        if ok and max(devs)<1e-7:
            hits.append(('tangent-incircle',c,max(devs)))
    print('circles through Q+2 seeds tangent to incircle:',len(hits))
    for h in hits: print('  circle',h[1],f'{h[2]:.0e}')
    # tangency between pairs of Q-circles? sample
    hits2=[]
    for c1,c2 in combinations(combos[:30],2):
        devs=[]
        ok=True
        for qi in range(nq):
            seeds=quadlist[qi]
            ctr1,r1=circle_through(seeds,*c1)
            ctr2,r2=circle_through(seeds,*c2)
            if ctr1 is None or ctr2 is None: ok=False;break
            d=np.linalg.norm(ctr1-ctr2)
            devs.append(min(abs(d-abs(r1-r2)),abs(d-(r1+r2)))/max(max(r1,r2),1e-9))
        if ok and max(devs)<1e-7:
            hits2.append((c1,c2,max(devs)))
    print('mutually tangent Q-circle pairs:',len(hits2))
    for h in hits2[:10]: print('  ',h[0],'~~',h[1],f'{h[2]:.0e}')

scan()
