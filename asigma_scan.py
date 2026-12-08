"""Incidence scan for Apollonius circles tangent to (PAB),(PCD),sigma in bicentric quads.
Objects per solution circle: center, radius, tangency points on each of the three circles.
Scan collinear triples + concyc across quads; filter trivialities."""
import numpy as np
from bicen_mega import build_bicen, circle3, coll3
from apol_scan import solve_tangent_circle
from funnel_scan import gather, full_pool, oncir, colarea
from itertools import combinations
from collections import defaultdict
import sys

def touchpoints(sol,cPAB,rPAB,cPCD,rPCD,I,rI,sg):
    x,r=sol[:2],sol[2]
    out={}
    # tangency point on circle i: along center line. For external tangency: ci + ri*(x-ci)/|x-ci|
    for nm,(ci,ri) in {'u1':(cPAB,rPAB),'u2':(cPCD,rPCD),'u3':(I,rI)}.items():
        d=np.linalg.norm(x-ci)
        if d<1e-12: continue
        out[nm]=ci+ri*(x-ci)/d
    return out

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 31
    rng=np.random.RandomState(seed)
    rows=[]
    tries=0
    while len(rows)<12 and tries<300:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        P=V['P'];I=V['I'];rI=V['rI']
        cPAB=V['cPAB'];cPCD=V['cPCD']
        _,rPAB=circle3(P,V['A'],V['B'])
        _,rPCD=circle3(P,V['C'],V['D'])
        sols=[]
        for sg in [(1,1,1),(-1,-1,1),(1,1,-1),(-1,-1,-1),(2,1,1),(1,-1,1),(-1,1,1),(2,-1,-1)]:
            for x0 in [np.array([a,b,r]) for a in (-0.4,0.0,0.4) for b in (-0.4,0.0,0.4) for r in (0.3,0.7)]:
                sol=solve_tangent_circle(cPAB,rPAB,cPCD,rPCD,I,rI,sg,x0=x0)
                if sol is not None and not any(np.linalg.norm(sol[:2]-s[1][:2])<1e-6 and abs(sol[2]-s[1][2])<1e-6 for s in sols):
                    sols.append((sg,sol))
        if len(sols)<2: continue
        rows.append((V,sols,cPAB,rPAB,cPCD,rPCD))
    print('quads with 2+ solutions:',len(rows),flush=True)
    if len(rows)<6: return
    # label solutions consistently: sort by radius
    # objects: c1,c2 centers; u1a/u1b touchpoints on (PAB) for each sol; u2a/u2b on (PCD); u3a/u3b on sigma
    def objs(V,sols,cPAB,rPAB,cPCD,rPCD):
        I=V['I'];rI=V['rI']
        ss=sorted(sols,key=lambda s:s[1][2])
        o={}
        for idx,tag in enumerate(('A','B')):
            sg,sol=ss[idx]
            o['c'+tag]=sol[:2]
            tp=touchpoints(sol,cPAB,rPAB,cPCD,rPCD,I,rI,sg)
            for k,v in tp.items(): o[k+tag]=v
        return o
    pools=[]
    for V,sols,cPAB,rPAB,cPCD,rPCD in rows:
        g=gather(V)
        base=full_pool(V,g) if len(g)>=16 else {k:v for k,v in V.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))}
        base.update(objs(V,sols,cPAB,rPAB,cPCD,rPCD))
        pools.append(base)
    APOL={'cA','cB','u1A','u1B','u2A','u2B','u3A','u3B'}
    scan=defaultdict(list)
    for p in pools:
        keys=sorted(p)
        for tri in combinations(keys,3):
            napol=sum(1 for k in tri if k in APOL)
            if napol<2: continue
            try: r=coll3(p[tri[0]],p[tri[1]],p[tri[2]])
            except Exception: continue
            if np.isfinite(r): scan[tri].append(r)
    hits=[]
    for tri,rs in scan.items():
        if len(rs)>=6:
            mx=max(rs)
            if mx<1e-9: hits.append(('EXACT',mx,tri,len(rs)))
    print('coll hits:',len(hits),flush=True)
    for h in sorted(hits,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3],flush=True)

if __name__=='__main__':
    main()
