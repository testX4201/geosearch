"""Long-running stochastic scatter scan over depth-2 pool: concyc + coll + concurrency.
Runs for hours; prints exact hits with provenance."""
import numpy as np
import sys, time
from itertools import combinations
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    hours=float(sys.argv[2]) if len(sys.argv)>2 else 4.0
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<8 and tries<400:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        p.pop('Kb',None)
        if len(p)>25: worlds.append(p)
    p0=worlds[0]
    keys=sorted(p0)
    n=len(keys)
    print('poolsize',n,'worlds',len(worlds),flush=True)
    def resn4(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return oncir(pts[3],c0,r0)
    def circle_thru(p,tri):
        c,r=circle3(p[tri[0]],p[tri[1]],p[tri[2]])
        return (c,r)
    hosts=[]
    for tri in [('Mb','Mc','Ha'),('A','B','C'),('B','I','C'),('B','H','C'),('Ja','Jb','Jc'),('B','Ia','C')]:
        try:
            c,r=circle_thru(p0,tri)
            if c is not None: hosts.append((tri,c,r))
        except Exception: pass
    hostmem={}
    for k in keys:
        ms=set()
        for hi,(tri,c,r) in enumerate(hosts):
            try:
                if oncir(p0[k],c,r)<1e-9: ms.add(hi)
            except Exception: pass
        hostmem[k]=ms
    def host_trivial(qt):
        ms=[hostmem.get(k,set()) for k in qt]
        inter=set.intersection(*ms) if all(ms) else set()
        return len(inter)>0
    t0=time.time()
    tested=0;hits=[]
    lines=[('O','H'),('O','I'),('A','I'),('O','K'),('A','H'),('O','N'),('I','H')]
    while time.time()-t0<hours*3600:
        qt=tuple(sorted(rng.choice(keys,size=4,replace=False)))
        if not symmetric_tuple_p(qt): continue
        if colarea(p0[qt[0]],p0[qt[1]],p0[qt[2]])<1e-3: continue
        tested+=1
        if host_trivial(qt): continue
        res=resn4(p0,qt)
        if res is not None and res<3e-5:
            ok=True;mx=0
            for w in worlds:
                if any(k not in w for k in qt): ok=False;break
                r=resn4(w,qt)
                if r is None or r>1e-8: ok=False;break
                mx=max(mx,r)
            if ok:
                hits.append(qt)
                print('CONCYC %.1e'%mx,qt,flush=True)
        # collinearity of 3
        if tested%3==0:
            q3=qt[:3]
            if coll3(p0[q3[0]],p0[q3[1]],p0[q3[2]])<1e-10:
                ok=True
                for w in worlds:
                    if any(k not in w for k in q3): ok=False;break
                    if coll3(w[q3[0]],w[q3[1]],w[q3[2]])>1e-9: ok=False;break
                if ok:
                    print('COLL',q3,flush=True)
        if tested%200000==0:
            print('progress tested',tested,'elapsed %.0f'%(time.time()-t0),flush=True)
    print('DONE tested',tested,'concyc hits',len(hits),flush=True)

if __name__=='__main__':
    main()
