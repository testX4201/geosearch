"""Deep conditional polygon scan: circles through vertex triples, their second intersections
with diagonals, orthocenters/centers of vertex triangles — scanned across conditioned families."""
import numpy as np
from itertools import combinations
import sys
from poly_mega import lineX, coll3, circle3, oncir, poly_from_gaps, pts, gen_pent_eqdiag3, gen_hex_parallel, gen_hex_eqmain

def cc_isect(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12 or dd>r1+r2+1e-9 or dd<abs(r1-r2)-1e-9: return None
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
    return q if np.linalg.norm(p-shared)<1e-6 else p

def circle_line_second(c,r,P,Q,through):
    d=Q-P;n=np.linalg.norm(d)
    if n<1e-12: return None
    d=d/n
    foot=P+np.dot(c-P,d)*d
    return 2*foot-through

def ortho(A,B,C):
    # orthocenter: A+B+C-2Oproj — general formula
    return A+B+C-2*circle_center_proj(A,B,C)

def circle_center_proj(A,B,C):
    c,r=circle3(A,B,C)
    return c if c is not None else np.array([0.,0.])

def build_deep(P,n):
    o={}
    V='ABCDEF'[:n]
    idx={c:i for i,c in enumerate(V)}
    # diagonal intersections (main diagonals + some sides)
    diags=[]
    for i in range(n):
        for j in range(i+2,n):
            if i==0 and j==n-1: continue
            diags.append((i,j))
    xs={}
    for a in range(len(diags)):
        for b in range(a+1,len(diags)):
            i,j=diags[a];k,l=diags[b]
            if len({i,j,k,l})<4: continue
            X=lineX(P[i],P[j],P[k],P[l])
            if X is not None and np.linalg.norm(X)<1e5:
                nm='X'+V[i]+V[j]+V[k]+V[l]
                o[nm]=X;xs[nm]=X
    # orthocenters of vertex triangles (consecutive + skip-one)
    for i in range(n):
        tri=(i,(i+1)%n,(i+2)%n)
        c,r=circle3(P[tri[0]],P[tri[1]],P[tri[2]])
        if c is not None:
            o['H'+V[tri[0]]+V[tri[1]]+V[tri[2]]]=P[tri[0]]+P[tri[1]]+P[tri[2]]-2*c
    # circumcenters omitted (coincident at origin)
    # second intersections of circles (vertex triples) with diagonals hmm — expensive; do Miquel pairs:
    # circle through 3 consecutive vertices ∩ circle through mirrored triple
    return o

def scan_deep(gen,tag,n=5,nworlds=6,seed0=0):
    worlds=[]
    tries=0
    while len(worlds)<nworlds and tries<6000:
        tries+=1
        rng=np.random.RandomState(tries*31+seed0)
        g=gen(rng)
        if g is None: continue
        th=poly_from_gaps(g,0.3)
        P=pts(th)
        objs=build_deep(P,n)
        if len(objs)>5: worlds.append((P,objs))
    print(tag,'worlds:',len(worlds),flush=True)
    if len(worlds)<5: return
    common=sorted(set.intersection(*[set(o) for _,o in worlds]))
    print(tag,'objects:',len(common),flush=True)
    V='ABCDEF'[:n]
    idx={c:i for i,c in enumerate(V)}
    nhits=0
    allpts=lambda t:dict(worlds[t][1])
    # coll object with vertex pairs; concyc 3obj+v / 2obj+2v; coll 3 objects
    for k in common:
        defset=set(idx[c] for c in k[1:] if c in idx)
        for vi,vj in combinations(range(n),2):
            if vi in defset or vj in defset: continue
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0]
                if coll3(worlds[t][1][k],P[vi],P[vj])>1e-8: ok=False;break
            if ok: nhits+=1;print('HIT',tag,'coll',k,V[vi]+V[vj],flush=True)
    for k1,k2,k3 in combinations(common,3):
        ok=True
        for t in range(len(worlds)):
            o=worlds[t][1]
            # reject coincident-point degeneracy
            if min(np.linalg.norm(o[k1]-o[k2]),np.linalg.norm(o[k2]-o[k3]),np.linalg.norm(o[k1]-o[k3]))<1e-6: ok=False;break
            if coll3(o[k1],o[k2],o[k3])>1e-7: ok=False;break
        if ok:
            nhits+=1;print('HIT',tag,'coll3obj',k1,k2,k3,flush=True)
    for k1,k2 in combinations(common,2):
        defset=set(idx[c] for c in k1[1:]+k2[1:] if c in idx)
        for vi,vj in combinations(range(n),2):
            if vi in defset or vj in defset: continue
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0];o=worlds[t][1]
                cw,rw=circle3(P[vi],o[k1],o[k2])
                if cw is None or rw<0.02 or rw>300: ok=False;break
                if oncir(P[vj],cw,rw)>1e-8: ok=False;break
            if ok:
                nhits+=1;print('HIT',tag,'concyc',k1,k2,V[vi]+V[vj],flush=True)
    print(tag,'hits:',nhits,flush=True)

if __name__=='__main__':
    scan_deep(gen_pent_eqdiag3,'pentAC=BD=CE',5,seed0=11)
    scan_deep(gen_hex_parallel,'hex-parallel',6,seed0=23)
    scan_deep(gen_hex_eqmain,'hexAD=BE=CF',6,seed0=37)
