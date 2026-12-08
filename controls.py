"""Control-test confirmed hits: parse hits, rebuild in cyclic-only random quads (objects
definable without tangential structure) and check whether relation persists.
Hits persisting in cyclic-only => cyclic-lane general theorems (then triviality analysis).
Hits failing both controls => bicentric-specific candidates."""
import numpy as np
from bicen_mega import build_bicen, build_world, lineX, incenter, foot
from bwcore import curvi_incircle
from funnel_scan import gather, full_pool, circle3, oncir, colarea
from funnel_coll import coll3
import sys

def randcyc_world(rng):
    while True:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.35 or max(gaps)>3.5: continue
        def pt(x): return np.array([np.cos(x),np.sin(x)])
        return [pt(a) for a in angs]

def build_cyclic_pool(A,B,C,D):
    """Mimic bicen_mega pool for a purely cyclic quad (no incircle objects)."""
    V=build_world(A,B,C,D)
    g=gather({'A':A,'B':B,'C':C,'D':D})
    p={}
    for k,v in V.items():
        if k in ('_circs',) or k=='rI': continue
        if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)):
            p[k]=v
    for kk,v in g.items():
        if v is not None and np.all(np.isfinite(v)): p[kk]=v
    return p

def concyc_res(p,qt):
    pts=[p[k] for k in qt]
    cc=circle3(pts[0],pts[1],pts[2])
    if cc is None: return None
    c,r=cc
    if r<0.02 or r>60: return None
    if colarea(pts[0],pts[1],pts[2])<1e-3: return None
    return max(oncir(pts[3],c,r),oncir(pts[4],c,r)) if len(qt)==5 else oncir(pts[3],c,r)

def control_test(hits,ncyc=15,seed=77):
    rng=np.random.RandomState(seed)
    cycworlds=[]
    while len(cycworlds)<ncyc:
        q=randcyc_world(rng)
        try: p=build_cyclic_pool(*q)
        except Exception: continue
        cycworlds.append(p)
    results=[]
    for qt in hits:
        if any(k not in cycworlds[0] for k in qt):
            results.append((qt,'obj-missing-in-cyclic',None)); continue
        rs=[]
        for w in cycworlds:
            if len(qt)==3: r=coll3(w[qt[0]],w[qt[1]],w[qt[2]])
            else: r=concyc_res(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            verdict='HOLDS-IN-CYCLIC-ONLY' if mx<1e-8 else ('weak %.1e'%mx if mx<0.05 else 'FAILS-in-cyclic (%.1e)'%mx)
            results.append((qt,verdict,mx))
    return results

HITS4=[
 ('Q','omCD','tPAB','tPCD'),
 ('E','omCD','tPAB','tPCD'),
 ('Q','omDA','tPBC','tPDA'),
 ('F','omDA','tPBC','tPDA'),
 ('F','Q','omDA','tPBC'),
 ('F','Q','omDA','tPDA'),
 ('E','Q','omCD','tPCD'),
 ('l1CD','l1DA','omCD','omDA'),
 ('l1CD','l1DA','omAB','omBC'),
 ('iPCD','iPDA','omCD','omDA'),
 ('iPCD','iPDA','omAB','omBC'),
 ('iPAB','iPBC','omCD','omDA'),
 ('iBCD','iDAB','omCD','omDA'),
 ('I','N','iPBC','omDA'),
 ('I','Mc','iPAB','omCD'),
 ('D','I','iDAB','omDA'),
 ('A','I','iCDA','omDA'),
 ('C','I','iCDA','omCD'),
 ('D','I','iBCD','omCD'),
 ('iBCD','iCDA','mCD','omCD'),
 ('iCDA','iDAB','mDA','omDA'),
 ('F','omCD','omDA','tCDA'),
 ('I','iPDA','omCD','tBCD'),
 ('I','iPAB','omDA','tCDA'),
 ('B','iPBC','l2DA','omDA'),
 ('A','iBCD','iPDA','l1CD'),
 ('iPAB','iPBC','l1CD','l1DA'),
 ('iBCD','iDAB','l1CD','l1DA'),
 ('iBCD','iDAB','l1AB','l1BC'),
 ('iPCD','iPDA','l1AB','l1BC'),
]
if __name__=='__main__':
    res=control_test(HITS4)
    for qt,v,mx in res:
        print(v, qt)
