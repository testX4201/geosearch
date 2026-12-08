"""concyc5 scan in triangle mixtilinear pool, B-C-symmetric tuples."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, colarea, oncir, symmetric_tuple
from tri_mix_scan import norm_tri, build_tri_mix_pool

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<12:
        q=norm_tri(rng)
        p=build_tri_mix_pool(*q)
        if len(p)>30: worlds.append(p)
    print('worlds:',len(worlds),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    p0=worlds[0]
    keys=sorted(p0)
    def onomega(k):
        return k in set('ABC') or k.startswith('mx')
    def ocount(qt): return len([k for k in qt if onomega(k)])
    cands=[]
    for qt in combinations(keys,5):
        if not symmetric_tuple(qt): continue
        if ocount(qt)>=3: continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands.append(qt)
    print('stage1 concyc5:',len(cands),flush=True)
    out=[]
    for qt in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out.append(('EXACT5',mx,qt))
    print('CONFIRMED concyc5:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
