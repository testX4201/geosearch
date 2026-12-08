"""Stochastic deep cross-coupling scan."""
import numpy as np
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
    keys=np.array(sorted(p0))
    DEPTH0={'A','B','C','I','Ia','Ib','Ic','H','O','G','N','K','Fe','Fa','Ja','Jb','Jc','Ub','Uc','Ha','Hb','Hc','Ma','Mb','Mc','Hp','Ra','Hext','Pext','Xhk'}
    DEEP=set(k for k in keys if k not in DEPTH0)
    def host(k):
        if k.startswith('x') and len(k)>2 and k[-1] in ('A','9','i'): return k[-1]
        if k.endswith('_A'): return 'A'
        if k.endswith('_9'): return '9'
        if k.endswith('_i'): return 'i'
        if k in ('A','B','C'): return 'om'
        if k in ('Ha','Hb','Hc','Ma','Mb','Mc','Fa','Fe'): return '9'
        if k in ('Fa','Ja','Jb','Jc'): return 'A'
        return None
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    tested=0;hits4=[];hits3=[]
    budget=250000
    while tested<budget:
        if rng.rand()<0.5:
            qt=tuple(sorted(rng.choice(keys,size=4,replace=False)))
            if not symmetric_tuple_p(qt): continue
            if sum(1 for k in qt if k in DEEP)<2: continue
            def lfamily(k):
                return k[:-1] if k.startswith('x') else k
            lf=[lfamily(k) for k in qt]
            if len(set(lf))<len(lf): continue
            # reject pairs of x-objects whose construction lines coincide in world0
            def provline(k):
                if k in PROV:
                    sn,tn=PROV[k]
                    if sn in p0 and tn in p0:
                        return (p0[sn],p0[tn])
                return None
            pls=[provline(k) for k in qt]
            skip=False
            for ii in range(4):
                for jj in range(ii+1,4):
                    if pls[ii] and pls[jj]:
                        (a1,b1),(a2,b2)=pls[ii],pls[jj]
                        if abs(coll3(a1,b1,a2))<1e-9 and abs(coll3(a1,b1,b2))<1e-9: skip=True
            if skip: continue
            hs=[host(k) for k in qt]
            for h in ('A','9','om','i'):
                if hs.count(h)>=3: break
            else:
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
                            # degeneracy check: no 3 exactly collinear, no coincident pair
                            pts=[worlds[0][k] for k in qt]
                            bad=False
                            for ii in range(4):
                                for jj in range(ii+1,4):
                                    if np.linalg.norm(pts[ii]-pts[jj])<1e-9: bad=True
                            from itertools import combinations as _cb
                            for tr in _cb(range(4),3):
                                if coll3(pts[tr[0]],pts[tr[1]],pts[tr[2]])<1e-11: bad=True
                            if not bad:
                                hits4.append((mx,qt))
                                print('CONCYC %.1e'%mx,qt,flush=True)
        else:
            tri=tuple(sorted(rng.choice(keys,size=3,replace=False)))
            if not symmetric_tuple_p(tri): continue
            if sum(1 for k in tri if k in DEEP)<1: continue
            # reject definitional: x-object line through other two members
            def provline3(k):
                if k in PROV:
                    sn,tn=PROV[k]
                    if sn in p0 and tn in p0: return (sn,tn)
                return None
            others=set(tri)
            skip3=False
            for k in tri:
                pl=provline3(k)
                if pl and pl[0] in others and pl[1] in others:
                    skip3=True
                # also: x-object line coincides with the line of the other two even if they're x-objects sharing provenance
            if skip3: continue
            r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
            tested+=1
            if np.isfinite(r) and r<3e-5:
                rs=[]
                for w in worlds:
                    if any(k not in w for k in tri): break
                    rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
                else:
                    mx=max(rs)
                    if mx<1e-9:
                        pts=[worlds[0][k] for k in tri]
                        bad=False
                        for ii in range(3):
                            for jj in range(ii+1,3):
                                if np.linalg.norm(pts[ii]-pts[jj])<1e-9: bad=True
                        if not bad:
                            hits3.append((mx,tri))
                            print('COLL %.1e'%mx,tri,flush=True)
    print('tested',tested,'hits4',len(hits4),'hits3',len(hits3),flush=True)

if __name__=='__main__':
    main()
