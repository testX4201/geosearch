"""Perpendicularity + tangency scan in depth-2 Feuerbach pool."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir
from tri_mix_scan import norm_tri
from feur3_scan import build_depth3
from feur5_scan import extra_depth2, PROV
from feur2_scan import symmetric_tuple_p

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<8 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_depth3(*q)
        if len(p)<30: continue
        x2=extra_depth2(p,*q)
        p.update({k:v for k,v in x2.items() if isinstance(v,np.ndarray)})
        p.pop('Kb',None)
        if len(p)>40: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    DEPTH0={'A','B','C','I','Ia','Ib','Ic','H','O','G','N','K','Fe','Fa','Ja','Jb','Jc','Ub','Uc','Ha','Hb','Hc','Ma','Mb','Mc','Hp','Ra','Hext','Pext','Xhk'}
    DEEP=set(k for k in keys if k not in DEPTH0)
    def perp(p,tri):
        x,y,z=[p[k] for k in tri]
        v1=x-y;v2=z-y
        n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
        if n1<1e-9 or n2<1e-9: return 9.0
        return abs(v1@v2)/(n1*n2)
    tested=0;hits=[]
    budget=150000
    while tested<budget:
        tri=tuple(sorted(rng.choice(np.array(keys),size=3,replace=False)))
        if not symmetric_tuple_p(tri): continue
        if sum(1 for k in tri if k in DEEP)<1: continue
        pts=[p0[k] for k in tri]
        ok=True
        for ii in range(3):
            for jj in range(ii+1,3):
                if np.linalg.norm(pts[ii]-pts[jj])<1e-9: ok=False
        if not ok: continue
        r=perp(p0,tri)
        if r<3e-5:
            tested+=1
            rs=[]
            for w in worlds:
                if any(k not in w for k in tri): break
                rs.append(perp(w,tri))
            else:
                mx=max(rs)
                if mx<1e-9:
                    hits.append((mx,tri))
                    print('PERP %.1e'%mx,tri,flush=True)
        else:
            tested+=1
    print('tested',tested,'hits',len(hits),flush=True)

if __name__=='__main__':
    main()
