"""Coupled second-intersection scan: X = (PQR) ∩ (P'Q'R') nonlinear depth-3 objects."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p

def cc_isect(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12: return None
    a=(dd*dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(max(h2,0))
    m=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return m+h*perp, m-h*perp

def second_isect(c1,r1,c2,r2,shared):
    r=cc_isect(c1,r1,c2,r2)
    if r is None: return None
    p,q=r
    return q if np.linalg.norm(p-shared)<1e-7 else p

def main():
    rng=np.random.RandomState(5)
    worlds=[]
    tries=0
    while len(worlds)<7 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        p.pop('Kb',None)
        if len(p)>25: worlds.append(p)
    p0=worlds[0]
    keys=sorted(p0)
    print('worlds:',len(worlds),flush=True)
    # build symmetric circles per world
    def circs_of(p):
        out={}
        for tri in combinations(sorted(p),3):
            if not symmetric_tuple_p(tri): continue
            if colarea(p[tri[0]],p[tri[1]],p[tri[2]])<2e-3: continue
            c,r=circle3(p[tri[0]],p[tri[1]],p[tri[2]])
            if c is None or r<0.1 or r>50: continue
            out[tri]=(c,r)
        return out
    cw0=circs_of(p0)
    print('circles:',len(cw0),flush=True)
    # candidate coupled pairs sharing exactly ONE point — second intersection is NEW nonlinear object
    keys2=list(cw0)
    si_objects={}  # name -> (tri1,tri2,shared)
    cnt=0
    for i in range(len(keys2)):
        for j in range(i+1,len(keys2)):
            t1,t2=keys2[i],keys2[j]
            sh=set(t1)&set(t2)
            if len(sh)!=1: continue
            # require BOTH triples contain mixed centers for nonlinearity: e.g. involve H/I/O/G mixture
            s1=set(t1);s2=set(t2)
            names=set('HIOGK')
            mix1=len(s1&names);mix2=len(s2&names)
            if mix1+mix2<2: continue
            cnt+=1
            if cnt>4000: break
            si_objects['si%d'%cnt]=(t1,t2,list(sh)[0])
        if cnt>4000: break
    print('si candidates:',len(si_objects),flush=True)
    # build per world
    def build_si(p):
        cf=circs_of(p)
        out={}
        for nm,(t1,t2,sh) in si_objects.items():
            if t1 not in cf or t2 not in cf: continue
            c1,r1=cf[t1];c2,r2=cf[t2]
            X=second_isect(c1,r1,c2,r2,p[sh])
            if X is None or np.linalg.norm(X)>1e5: continue
            out[nm]=X
        return out
    bs=[build_si(w) for w in worlds]
    common=[nm for nm in si_objects if all(nm in b for b in bs)]
    print('common si objects:',len(common),flush=True)
    if not common: return
    # scan: concyc of si-object with 3 symmetric pool triples; coll with pool pairs
    hits=[]
    pool_keys=keys
    for nm in common[:1500]:
        for tri in combinations(pool_keys,3):
            if not symmetric_tuple_p(tri): continue
            c,r=circle3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
            if c is None: continue
            if oncir(bs[0][nm],c,r)<1e-9:
                ok=True
                for wi in range(1,len(worlds)):
                    w=worlds[wi]
                    cw,rw=circle3(w[tri[0]],w[tri[1]],w[tri[2]])
                    if cw is None or oncir(bs[wi][nm],cw,rw)>1e-8: ok=False;break
                if ok:
                    hits.append((nm,tri))
                    print('SI-CONCYC',nm,si_objects[nm],'on',tri,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
