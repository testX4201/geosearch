"""Cross-coupling scan: tuples must mix incircle-family AND excircle-family objects."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir
from tri_mix_scan import norm_tri
from feur3_scan import build_depth3
from feur2_scan import symmetric_tuple_p

INC={'I','Fe','Hp'}  # incircle/incenter family (Hp is neutral-ish but orthocentric)
EXC={'Ia','Fa','Ja','Jb','Jc','Ra','Ib','Ic','Ub','Uc','Hext','Pext'}
NEUTRALINC={'I','Fe'}
NEUTRALEXC={'Ia','Fa','Ja','Jb','Jc','Ra','Ub','Uc','Hext','Pext'}
def mixed(qt):
    has_i=any(k in NEUTRALINC or k.startswith('dFaI_') or k.startswith('dRaI') for k in qt)
    has_e=any(k in NEUTRALEXC or k.endswith('_A') for k in qt)
    return has_i and has_e

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<12 and tries<400:
        tries+=1
        q=norm_tri(rng)
        p=build_depth3(*q)
        if len(p)>30: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    EXC_A={'Fa','Ja','Jb','Jc'}|{k for k in keys if k.endswith('_A') and (k.startswith('dFa') or k.startswith('dRa'))}
    W9={'Ha','Hb','Hc','Ma','Mb','Mc','Fa','Fe'}|{k for k in keys if k.endswith('_9') and (k.startswith('dFa') or k.startswith('dRa'))}
    def trivialish(qt):
        if len([k for k in qt if k in set('ABC')])>=3: return True
        if len([k for k in qt if k in W9])>=3: return True
        if len([k for k in qt if k in EXC_A])>=3: return True
        return False
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple_p(qt): continue
        if not mixed(qt): continue
        if trivialish(qt): continue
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
    print('CONFIRMED mixed concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:35]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # mixed collinearities
    out=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if not mixed(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED mixed coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
