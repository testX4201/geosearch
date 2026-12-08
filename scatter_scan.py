"""Stochastic concyc scan: random symmetric tuple sampling over the deep intersection pool."""
import numpy as np
import sys
from tri_scan import circle3, colarea, oncir, symmetric_tuple
from inter_scan import build_inter_pool
from tri_mix_scan import norm_tri

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<10:
        q=norm_tri(rng)
        p=build_inter_pool(*q)
        if len(p)>60: worlds.append(p)
    p0=worlds[0]
    keys=sorted(p0)
    print('poolsize',len(keys),flush=True)
    INTER=[k for k in keys if k.startswith('x') or k.startswith('z')]
    def onomega(k): return k in set('ABC') or k.startswith('mx')
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    tested=0;hits=[]
    budget=400000
    while tested<budget:
        qt=tuple(sorted(rng.choice(keys,size=4,replace=False)))
        if not symmetric_tuple(qt): continue
        if sum(1 for k in qt if k in INTER)<2: continue
        if len([k for k in qt if onomega(k)])>=3: continue
        res=resn(p0,qt)
        tested+=1
        if res is not None and res<3e-5:
            rs=[]
            for w in worlds:
                if any(k not in w for k in qt): break
                r=resn(w,qt)
                if r is None: break
                rs.append(r)
            else:
                mx=max(rs)
                if mx<1e-8:
                    hits.append((mx,qt))
                    print('HIT %.1e'%mx,qt,flush=True)
    print('tested',tested,'hits',len(hits),flush=True)

if __name__=='__main__':
    main()
