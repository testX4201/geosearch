"""Random-control universality tests for object hits in special polygon classes."""
import numpy as np
from miner3 import convex_hull_order,degenerate
from poly_triager import target_res

def random_tangential(n,rng):
    for _ in range(200):
        z=rng.normal(0,.55,n-1)
        from tangent_miner import tpoints_np
        P=tpoints_np(z,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):return P
    return None

def tangential_universal(hit,n,trials=4,seed=123):
    rng=np.random.RandomState(seed+n)
    vals=[]
    for _ in range(trials):
        P=random_tangential(n,rng)
        if P is None:return False,[]
        try:vals.append(float(target_res(P,hit)))
        except Exception:return False,vals
    finite=[v for v in vals if v<100]
    return len(finite)>=2 and max(finite)<1e-8,vals


def random_cyclic(n,rng):
    for _ in range(200):
        th=np.sort(rng.rand(n)*2*np.pi)
        if min(np.diff(np.r_[th,th[0]+2*np.pi]))<0.12:continue
        P=np.c_[np.cos(th),np.sin(th)]
        if convex_hull_order(P,n) and not degenerate(P,n):return P
    return None

def cyclic_universal(hit,n,trials=4,seed=456):
    rng=np.random.RandomState(seed+n)
    vals=[]
    for _ in range(trials):
        P=random_cyclic(n,rng)
        if P is None:return False,[]
        try:vals.append(float(target_res(P,hit)))
        except Exception:return False,vals
    finite=[v for v in vals if v<100]
    return len(finite)>=2 and max(finite)<1e-8,vals
