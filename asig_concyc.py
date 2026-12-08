"""concyc scan for Apollonius sigma-coupled objects (u-points, centers) + full pool."""
import numpy as np
from bicen_mega import build_bicen, circle3
from apol_scan import solve_tangent_circle
from funnel_scan import gather, full_pool, oncir, colarea
from itertools import combinations
from collections import defaultdict
import sys

def main():
    rng=np.random.RandomState(17)
    rows=[]
    tries=0
    while len(rows)<10 and tries<200:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        P,I,rI=V['P'],V['I'],V['rI']
        cPAB=V['cPAB'];cPCD=V['cPCD']
        _,rPAB=circle3(P,V['A'],V['B'])
        _,rPCD=circle3(P,V['C'],V['D'])
        sols=[]
        for x0 in [np.array([a,b,r]) for a in (-0.5,0.0,0.5) for b in (-0.5,0.0,0.5) for r in (0.25,0.6,1.2,2.0)]:
            sol=solve_tangent_circle(cPAB,rPAB,cPCD,rPCD,I,rI,(1,1,1),x0=x0)
            if sol is not None and not any(np.linalg.norm(sol[:2]-t[:2])<1e-6 and abs(sol[2]-t[2])<1e-6 for t in sols):
                sols.append(sol)
        if len(sols)<2: continue
        def tp(sol,ci,ri):
            x=sol[:2];d=np.linalg.norm(x-ci)
            return ci+ri*(x-ci)/d
        s1,s2=sols[0],sols[1]
        g=gather(V)
        base=full_pool(V,g) if len(g)>=16 else {k:v for k,v in V.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))}
        base.update({'acA':s1[:2],'acB':s2[:2],
            'u1A':tp(s1,cPAB,rPAB),'u1B':tp(s2,cPAB,rPAB),
            'u2A':tp(s1,cPCD,rPCD),'u2B':tp(s2,cPCD,rPCD),
            'u3A':tp(s1,I,rI),'u3B':tp(s2,I,rI)})
        rows.append({k:v for k,v in base.items() if v is not None and isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))})
    print('rows:',len(rows),flush=True)
    APOL={'acA','acB','u1A','u1B','u2A','u2B','u3A','u3B'}
    scan=defaultdict(list)
    for p in rows:
        keys=sorted(p)
        for qt in combinations(keys,4):
            napol=sum(1 for k in qt if k in APOL)
            if napol<2: continue
            pts=[p[k] for k in qt]
            cc=circle3(pts[0],pts[1],pts[2])
            if cc is None or cc[0] is None: continue
            c,r=cc
            if r<0.02 or r>200 or colarea(pts[0],pts[1],pts[2])<1e-3: continue
            res=oncir(pts[3],c,r)
            if np.isfinite(res): scan[qt].append(res)
    hits=[]
    for qt,rs in scan.items():
        if len(rs)>=7:
            mx=max(rs)
            if mx<1e-8: hits.append(('EXACT4',mx,qt,len(rs)))
    print('concyc hits:',len(hits),flush=True)
    for h in sorted(hits,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3],flush=True)

if __name__=='__main__':
    main()
