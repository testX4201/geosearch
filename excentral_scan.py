"""Excentral-triangle mixtilinear scan: run the tri-mix funnel on IaIbIc."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, symmetric_tuple, excenter
from tri_mix_scan import norm_tri, build_tri_mix_pool

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<12:
        q=norm_tri(rng)
        A,B,C=q
        Ia=excenter(A,B,C,'A');Ib=excenter(A,B,C,'B');Ic=excenter(A,B,C,'C')
        if any(x is None for x in (Ia,Ib,Ic)): continue
        # excentral triangle as a triangle in the plane — build pool on it directly
        # NOTE: mixtilinear solver assumes vertices on unit circle; rescale/translate first
        import numpy.linalg as la
        c0,r0=circle3(Ia,Ib,Ic)
        if c0 is None: continue
        def nrm(x): return (x-c0)/r0
        p=build_tri_mix_pool(nrm(Ia),nrm(Ib),nrm(Ic))
        if len(p)>30:
            # map back so cross-world geometry consistent — keep normalized, consistent across worlds anyway
            worlds.append(p)
    print('worlds:',len(worlds),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    p0=worlds[0]
    keys=sorted(p0)
    def onomega(k): return k in set('ABC') or k.startswith('mx')
    def ocount(qt): return len([k for k in qt if onomega(k)])
    out=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    print('stage1 coll:',len(cands),flush=True)
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple(qt): continue
        if ocount(qt)>=3: continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    print('stage1 concyc:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out4.append(('CONCYC',mx,qt))
    print('CONFIRMED concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
