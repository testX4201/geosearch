"""Circle-circle tangency scan: B-C-symmetric constructed circles vs host circles."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, foot, incenter
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p

def hosts(p):
    """host circles: (name, center, radius)"""
    out=[]
    N=p['N'];I=p['I'];Ia=p['Ia']
    r9=np.linalg.norm(N-p['Ha'])
    out.append(('w9',N,r9))
    out.append(('Om',np.array([0.0,0.0]),1.0))
    TI=foot(I,p['B'],p['C'])
    ri=np.linalg.norm(I-TI)
    out.append(('wi',I,ri))
    ra=np.linalg.norm(Ia-p['Ja'])
    out.append(('wA',Ia,ra))
    c1,r1=circle3(p['B'],I,p['C'])
    if c1 is not None: out.append(('BIC',c1,r1))
    c2,r2=circle3(p['B'],p['H'],p['C'])
    if c2 is not None: out.append(('BHC',c2,r2))
    return out

def tangency(c1,r1,c2,r2):
    """0 if tangent (internal or external) else residual"""
    d=np.linalg.norm(c1-c2)
    return min(abs(d-(r1+r2)),abs(d-abs(r1-r2)))

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<10 and tries<400:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        p.pop('Kb',None)
        if len(p)>25: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    H0=hosts(p0)
    # enumerate symmetric triples -> circles, test tangency with each host
    DEPTH0={'A','B','C','I','Ia','Ib','Ic','H','O','G','N','K','Fe','Fa','Ja','Jb','Jc','Ub','Uc','Ha','Hb','Hc','Ma','Mb','Mc'}
    hostnames=[h[0] for h in H0]
    hits=[]
    tested=0
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if colarea(p0[tri[0]],p0[tri[1]],p0[tri[2]])<1e-3: continue
        c0,r0=circle3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if c0 is None or r0<0.03 or r0>300: continue
        for hn,hc,hr in H0:
            res=tangency(c0,r0,hc,hr)
            if res<3e-5:
                tested+=1
                # confirm across worlds
                rs=[]
                for w in worlds:
                    if any(k not in w for k in tri): break
                    cw,rw=circle3(w[tri[0]],w[tri[1]],w[tri[2]])
                    if cw is None: break
                    hw=dict((h[0],(h[1],h[2])) for h in hosts(w))
                    if hn not in hw: break
                    hc2,hr2=hw[hn]
                    rs.append(tangency(cw,rw,hc2,hr2))
                else:
                    mx=max(rs)
                    if mx<1e-8:
                        hits.append((mx,tri,hn))
                        print('TANGENT %.1e'%mx,tri,'with',hn,flush=True)
    print('tested-hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
