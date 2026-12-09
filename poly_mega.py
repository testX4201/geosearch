"""Conditional cyclic polygon megascan — multiple condition families, deep objects.
Parallel chord(ij) ∥ chord(kl) ⟺ thi+thj = thk+thl (mod 2pi) — linear.
Perpendicular ⟺ sums differ by pi. Equal chords ⟺ equal gaps (piecewise linear)."""
import numpy as np
from itertools import combinations
import sys

def lineX(P,Q,R,S):
    d1=Q-P;d2=S-R
    M=np.array([[d1[0],-d2[0]],[d1[1],-d2[1]]])
    det=np.linalg.det(M)
    if abs(det)<1e-11: return None
    t=np.linalg.solve(M,R-P)
    return P+t[0]*d1

def coll3(A,B,C):
    return abs(np.cross(B-A,C-A))/max(1e-9,np.linalg.norm(B-A)*np.linalg.norm(C-A))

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

def perp(u,v):
    return abs(u@v)/(np.linalg.norm(u)*np.linalg.norm(v)+1e-30)

def poly_from_gaps(gaps,phase=0.3):
    th=[phase]
    for g in gaps[:-1]:
        th.append(th[-1]+g)
    return np.array(th)

def pts(th):
    return np.stack([np.cos(th),np.sin(th)],axis=1)

def build_objects(P,n):
    """deep object set for n-gon: diagonal intersections, then second-layer intersections."""
    o={}
    V='ABCDEF'[:n]
    idx={c:i for i,c in enumerate(V)}
    lines={}
    for i in range(n):
        for j in range(i+2,n):
            if i==0 and j==n-1: continue  # skip closing side
            lines[V[i]+V[j]]=(P[i],P[j])
    # all line intersections
    lkeys=sorted(lines)
    for i in range(len(lkeys)):
        for j in range(i+1,len(lkeys)):
            k1,k2=lkeys[i],lkeys[j]
            if len(set(k1+k2))<4: continue
            (p1,q1),(p2,q2)=lines[k1],lines[k2]
            X=lineX(p1,q1,p2,q2)
            if X is not None and np.linalg.norm(X)<1e5:
                o['X'+k1+k2]=X
    return o,lines

def scan(gen,tag,n=5,nworlds=6,seed0=0):
    worlds=[]
    tries=0
    while len(worlds)<nworlds and tries<6000:
        tries+=1
        rng=np.random.RandomState(tries*31+seed0)
        g=gen(rng)
        if g is None: continue
        ok=True
        for phase in (0.3,1.7):
            th=poly_from_gaps(g,phase)
            P=pts(th)
            objs,lines=build_objects(P,n)
            if len(objs)>3:
                worlds.append((P,objs))
                break
    print(tag,'worlds:',len(worlds),flush=True)
    if len(worlds)<5: return 0
    common=sorted(set.intersection(*[set(o) for _,o in worlds]))
    print(tag,'common objects:',len(common),flush=True)
    V='ABCDEF'[:n]
    idx={c:i for i,c in enumerate(V)}
    nhits=0
    # collinearity with vertex pairs (excluding defining)
    for k in common:
        defset=set(idx[c] for c in k[1:] if c in idx)
        for vi,vj in combinations(range(n),2):
            if vi in defset or vj in defset: continue
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0]
                if coll3(worlds[t][1][k],P[vi],P[vj])>1e-8: ok=False;break
            if ok:
                nhits+=1;print('HIT',tag,'coll',k,V[vi]+V[vj],flush=True)
    # concyc: 2 objects + 2 vertices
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
    # concyc: 3 objects + 1 vertex hmm — plus 4 objects
    for k1,k2,k3 in combinations(common,3):
        ok=True
        for t in range(len(worlds)):
            o=worlds[t][1]
            cw,rw=circle3(o[k1],o[k2],o[k3])
            if cw is None or rw<0.02 or rw>300: ok=False;break
        # need 4th — skip for now
    print(tag,'hits:',nhits,flush=True)
    return nhits

# ---- condition family generators (exact by construction) ----
def gen_pent_eqdiag3(rng):
    """AC=BD=CE: g0=g2,g1=g3"""
    g0=0.3+rng.rand()*0.7;g1=0.3+rng.rand()*0.7
    g4=2*np.pi-2*g0-2*g1
    if g4<0.3: return None
    return [g0,g1,g0,g1,g4]

def gen_hex_parallel(rng):
    """hexagon ABCDEF with AB∥DE, BC∥EF: (thA+thB)=(thD+thE), (thB+thC)=(thE+thF)
    gaps: g0..g5. sums: 2ph+... — use zero-sum linear constraints on gaps:
    AB∥DE ⟺ g0+g1+g2+g3 = ... hmm — derive: thD+thE - thA-thB = 2(g1+g2+g3)-(... hmm simpler: param by angles.
    thB-thA = g0 etc. AB∥DE ⟺ thA+thB ≡ thD+thE.
    thA+thB = 2thA+g0; thD+thE = 2thA+2(g0+g1+g2)+g3.
    equality mod 2pi: 2(g0+g1+g2)+g3 - g0 = g0+2g1+2g2+g3 ≡ 0 mod 2pi — half-values also valid (mod pi).
    treat mod pi: g0+2g1+2g2+g3 = pi or 2pi. constructively: pick g0,g1,g2, set g3 = pi - (g0+2g1+2g2) mod pi hmm — messy; use = pi exactly branch.
    BC∥EF: similarly g1+2g2+2g3+g4 = pi or 2pi."""
    for attempt in range(50):
        g0=0.25+rng.rand()*0.6;g1=0.25+rng.rand()*0.6;g2=0.25+rng.rand()*0.6
        for br1 in (np.pi,2*np.pi):
            g3=br1-(g0+2*g1+2*g2)
            if g3<0.2 or g3>1.5: continue
            for br2 in (np.pi,2*np.pi):
                g4=br2-(g1+2*g2+2*g3)
                if g4<0.2 or g4>1.5: continue
                g5=2*np.pi-(g0+g1+g2+g3+g4)
                if g5<0.2: continue
                return [g0,g1,g2,g3,g4,g5]
    return None

def gen_hex_eqmain(rng):
    """hexagon with AD=BE=CF hmm — long diagonals equal. arc AD = g0+g1+g2 (half-circle-ish).
    AD=BE ⟺ g0+g1+g2 = g1+g2+g3 or supplementary ⟹ g0=g3 (branch). BE=CF ⟹ g1=g4. leaves g2,g5 free-ish 2 dof"""
    g0=0.25+rng.rand()*0.5;g1=0.25+rng.rand()*0.5;g2=0.3+rng.rand()*0.8
    g5=2*np.pi-2*g0-2*g1-g2
    if g5<0.25: return None
    return [g0,g1,g2,g0,g1,g5]

def main():
    scan(gen_pent_eqdiag3,'PENT-AC=BD=CE',5)
    scan(gen_hex_parallel,'HEX-AB//DE,BC//EF',6)
    scan(gen_hex_eqmain,'HEX-AD=BE=CF',6)

if __name__=='__main__':
    main()

if __name__=='__main__':
    scan(gen_pent_eqdiag3,'pentAC=BD=CE',n=5,seed0=11)
    scan(gen_hex_parallel,'hexAB∥DE,BC∥EF',n=6,seed0=23)
