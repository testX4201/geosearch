"""Kill-test harnesses for backward-invention candidates.
1. invert_test: if a relation among points holds both before AND after arbitrary inversion
   (with all constructions re-derived in the inverted image), it's inversively trivial -> weak.
   Note: cyclicity is preserved under inversion (circle->circle), so a cyclic-quad theorem
   that survives arbitrary inversion is'inversive-universal' — likely reducible.
2. mpmath 50-digit verification.
"""
import numpy as np

def invert_pts(P,c,r=1.0):
    d=P-c
    d2=d@d
    return c+d*r*r/d2

def check50(build_fn, relation_fn, nquads=8, digits=50):
    """build_fn: construct dict of mpmath points from angles; relation_fn: returns residual.
    Returns max residual across quads at 50 digits."""
    import mpmath as mp
    mp.mp.dps=digits
    rng=np.random.RandomState(123)
    worst=mp.mpf('0')
    cnt=0
    while cnt<nquads:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        mangs=[mp.mpf(float(a)) for a in angs]
        V=build_fn(mangs,mp)
        r=relation_fn(V,mp)
        if r is None: continue
        worst=max(worst,abs(r))
        cnt+=1
    return worst
print('harness ready')
