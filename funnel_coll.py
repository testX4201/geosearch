"""Collinearity funnel scan: full pool + curvi objects, triples containing >=1 curvi object."""
import numpy as np
from bicen_mega import build_bicen
from bwcore import curvi_incircle
from itertools import combinations
import sys
from funnel_scan import gather, full_pool, CURVI_PREFIXES

def coll3(A,B,C):
    v1=B-A;v2=C-A
    n1=np.hypot(*v1)
    if n1<1e-12: return 99
    return abs(np.cross(v1,v2))/n1

def tautological(tri):
    onAC=lambda k: k in ('A','C','P') or k.startswith('l1')
    onBD=lambda k: k in ('B','D','P') or k.startswith('l2')
    if all(onAC(k) for k in tri): return True
    if all(onBD(k) for k in tri): return True
    s=set(tri)
    if s in ({'I','O','P'},{'E','F','Q'},{'B','D','P'},{'A','C','P'},{'O','P','Q'},{'I','P','Q'},{'I','O','Q'}): return True
    # definitional: O,cX,omX ; vertex sides with E,F
    if len([k for k in tri if k in ('A','B','E')])==3 or s<= {'A','B','E'}: return True
    sidepairs=[('A','B','E'),('C','D','E'),('B','C','F'),('A','D','F')]
    for sp in sidepairs:
        if s==set(sp): return True
    # O,cX,omX triples
    wed=['AB','BC','CD','DA']
    for w in wed:
        if s=={'O','c'+w,'om'+w}: return True
    return False

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 42
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<18 and tries<400:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        g=gather(V)
        if len(g)<16: continue
        worlds.append(full_pool(V,g))
    print('worlds:',len(worlds),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    cands=[]
    for tri in combinations(keys,3):
        if tautological(tri): continue
        if not any(k in CURVI_PREFIXES for k in tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<1e-4: cands.append(tri)
    print('stage1 coll candidates:',len(cands),flush=True)
    out=[]
    for tri in cands:
        rs=[coll3(w[tri[0]],w[tri[1]],w[tri[2]]) for w in worlds]
        mx=max(rs)
        if mx<1e-9: out.append(('EXACT',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:40]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
