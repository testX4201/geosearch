"""Cross-family scan: curvilinear objects x orthocenter/symmedian objects in bicentric quads.
This cross-family space is untouched by inversion-pair kills (h/s objects don't invert
to curvi objects trivially)."""
import numpy as np
from bicen_mega import build_bicen
from funnel_scan import gather, full_pool, circle3, oncir, colarea
from funnel_coll import coll3
from hscan import extend_pool
from itertools import combinations
from collections import defaultdict
import sys

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 42
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<16 and tries<400:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        g=gather(V)
        if len(g)<16: continue
        p=extend_pool(full_pool(V,g))
        worlds.append({k:v for k,v in p.items() if v is not None and isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))})
    print('worlds:',len(worlds),flush=True)
    CURVI=set()
    for w in ('AB','BC','CD','DA'):
        for pre in ('c','om','l1','l2'): CURVI.add(pre+w)
    def iscurvi(k): return k in CURVI
    def ishs(k): return k[0] in 'hs' and len(k)>2
    scan=defaultdict(list)
    for p in worlds:
        keys=sorted(p)
        for qt in combinations(keys,4):
            # require at least one curvi AND at least one h/s object — cross-family only
            if not any(iscurvi(k) for k in qt): continue
            if not any(ishs(k) for k in qt): continue
            pts=[p[k] for k in qt]
            cc=circle3(pts[0],pts[1],pts[2])
            if cc is None or cc[0] is None: continue
            c,r=cc
            if r<0.02 or r>200 or colarea(pts[0],pts[1],pts[2])<1e-3: continue
            res=oncir(pts[3],c,r)
            if np.isfinite(res): scan[qt].append(res)
    hits=[]
    for qt,rs in scan.items():
        if len(rs)>=12:
            mx=max(rs)
            if mx<1e-8: hits.append(('EXACT4',mx,qt,len(rs)))
    print('cross concyc hits:',len(hits),flush=True)
    for h in sorted(hits,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3],flush=True)
    # collinear: 1 curvi + 1 hs + 1 anything
    scan2=defaultdict(list)
    for p in worlds:
        keys=sorted(p)
        for tri in combinations(keys,3):
            if not any(iscurvi(k) for k in tri): continue
            if not any(ishs(k) for k in tri): continue
            r=coll3(p[tri[0]],p[tri[1]],p[tri[2]])
            if np.isfinite(r): scan2[tri].append(r)
    hits2=[]
    for tri,rs in scan2.items():
        if len(rs)>=12:
            mx=max(rs)
            if mx<1e-9: hits2.append(('COLL',mx,tri,len(rs)))
    print('cross coll hits:',len(hits2),flush=True)
    for h in sorted(hits2,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3],flush=True)

if __name__=='__main__':
    main()
