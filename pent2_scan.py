"""Conditional cyclic pentagon scan — exact constructive gap parametrization.
Family 1: AC=BD=CE ⟺ g0=g2, g1=g3 (2 free params)."""
import numpy as np
from itertools import combinations
import sys

def lineX(P,Q,R,S):
    d1=Q-P;d2=S-R
    M=np.array([[d1[0],-d2[0]],[d1[1],-d2[1]]])
    det=np.linalg.det(M)
    if abs(det)<1e-12: return None
    t=np.linalg.solve(M,R-P)
    return P+t[0]*d1

def coll3(A,B,C):
    return abs(np.cross(B-A,C-A))

def circle3(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-9: return None,None
    p2=A@A;q2=B@B;r2=C@C
    ux=(p2*(B[1]-C[1])+q2*(C[1]-A[1])+r2*(A[1]-B[1]))/d
    uy=(p2*(C[0]-B[0])+q2*(A[0]-C[0])+r2*(B[0]-A[0]))/d
    c=np.array([ux,uy])
    return c,np.linalg.norm(c-A)

def oncir(P,c,r):
    return abs(np.linalg.norm(P-c)-r)

def pent_from_gaps(gaps,phase):
    th=[phase]
    for g in gaps[:4]:
        th.append(th[-1]+g)
    return np.array(th)

def pts(th):
    return np.stack([np.cos(th),np.sin(th)],axis=1)

def objects(P):
    o={}
    V='ABCDE'
    idx={c:i for i,c in enumerate(V)}
    # diagonal-diagonal intersections
    pairs=[('A','C'),('B','D'),('C','E'),('A','D'),('B','E')]
    for i in range(len(pairs)):
        for j in range(i+1,len(pairs)):
            a,b=pairs[i];c,d=pairs[j]
            if len({a,b,c,d})<4: continue
            X=lineX(P[idx[a]],P[idx[b]],P[idx[c]],P[idx[d]])
            if X is not None and np.linalg.norm(X)<1e6: o['X'+a+b+c+d]=X
    # side-diagonal intersections
    sides=[('A','B'),('B','C'),('C','D'),('D','E'),('E','A')]
    for s,(a,b) in enumerate(sides):
        for (c,d) in pairs:
            if a in (c,d) or b in (c,d): continue
            X=lineX(P[idx[a]],P[idx[b]],P[idx[c]],P[idx[d]])
            if X is not None and np.linalg.norm(X)<1e6: o['S'+a+b+c+d]=X
    return o

def scan_family(gen,tag,nworlds=7):
    """gen: function(rng)->gaps or None. scan conclusions across worlds."""
    worlds=[]
    tries=0
    while len(worlds)<nworlds and tries<3000:
        tries+=1
        g=gen(np.random.RandomState(tries*13+hash(tag)%1000))
        if g is None: continue
        for phase in (0.3,):
            th=pent_from_gaps(g,phase)
            P=pts(th)
            objs=objects(P)
            if len(objs)>5: worlds.append((P,objs))
            break
    print(tag,'worlds:',len(worlds),flush=True)
    if len(worlds)<5: return
    common=sorted(set.intersection(*[set(o) for _,o in worlds]))
    hits=[]
    P0=worlds[0][0]
    # test each object: on circumcircle? fixed vertex collinearity? concyc of object pairs+vertices?
    for k in common:
        vals=[o[k] for _,o in worlds]
        if all(abs(np.linalg.norm(v)-1)<1e-9 for v in vals):
            hits.append((tag,'onOmega',k));print('HIT',tag,k,'on circumcircle',flush=True)
        idx={c:i for i,c in enumerate('ABCDE')}
        defset=set(idx[c] for c in k[1:] if c in idx)
        for vi in range(5):
            for vj in range(vi+1,5):
                if vi in defset or vj in defset: continue
                ok=True
                for t in range(len(worlds)):
                    P=worlds[t][0]
                    if coll3(worlds[t][1][k],P[vi],P[vj])>1e-8: ok=False;break
                if ok:
                    hits.append((tag,'coll',k,vi,vj));print('HIT',tag,k,'collinear with',vi,vj,flush=True)
    # object-object-vertex concyc
    for k1,k2 in combinations(common,2):
        for vi in range(5):
            c0,r0=circle3(P0[vi],worlds[0][1][k1],worlds[0][1][k2])
            if c0 is None: continue
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0]
                cw,rw=circle3(P[vi],worlds[t][1][k1],worlds[t][1][k2])
                if cw is None: ok=False;break
                # 4th point: another vertex?
            # hmm — need 4th point — test pairs of vertices+2 objects
    idx={c:i for i,c in enumerate('ABCDE')}
    for k1,k2 in combinations(common,2):
        defset=set(idx[c] for c in k1[1:]+k2[1:] if c in idx)
        for vi,vj in combinations(range(5),2):
            if vi in defset or vj in defset: continue
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0]
                o=worlds[t][1]
                cw,rw=circle3(P[vi],o[k1],o[k2])
                if cw is None or rw<0.05 or rw>200: ok=False;break
                if oncir(P[vj],cw,rw)>1e-8: ok=False;break
            if ok:
                hits.append((tag,'concyc',k1,k2,vi,vj));print('HIT',tag,'concyc',k1,k2,vi,vj,flush=True)
    print(tag,'stage1 hits:',len(hits),flush=True)

def gen1(rng):
    g0=0.3+rng.rand()*0.8
    g1=0.3+rng.rand()*0.8
    g4=2*np.pi-2*g0-2*g1
    if g4<0.25: return None
    return [g0,g1,g0,g1,g4]

def main():
    scan_family(gen1,'AC=BD=CE')

if __name__=='__main__':
    main()
