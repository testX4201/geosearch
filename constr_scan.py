"""Fast constructive coupled-condition pentagon/hexagon scans."""
import numpy as np
from itertools import combinations
from collections import Counter
from nc_hex import lineX, coll3, circle3, oncir, perp, para

def buildX(P,n):
    V='ABCDEF'[:n]
    lines={}
    for i,j in combinations(range(n),2):
        lines[(i,j)]=(P[i],P[j])
    Xs={};lk={}
    ks=list(lines)
    for a in range(len(ks)):
        for b in range(a+1,len(ks)):
            k1,k2=ks[a],ks[b]
            if set(k1)&set(k2): continue
            X=lineX(*lines[k1],*lines[k2])
            if X is not None and np.linalg.norm(X)<80:
                nm='X'+''.join(V[q] for q in k1+k2)
                Xs[nm]=X;lk[nm]=(k1,k2)
    return Xs,lk

def scanworld(P,n):
    Xs,lk=buildX(P,n)
    V='ABCDEF'[:n]
    out=set()
    items=list(Xs.items())
    for i1,i2,i3 in combinations(range(len(items)),3):
        n1,n2,n3=items[i1][0],items[i2][0],items[i3][0]
        l1,l2,l3=lk[n1],lk[n2],lk[n3]
        cnt=Counter([l1[0],l1[1],l2[0],l2[1],l3[0],l3[1]])
        if max(cnt.values())>=2: continue
        if coll3(items[i1][1],items[i2][1],items[i3][1])<1e-9:
            out.add(('coll3',)+tuple(sorted([n1,n2,n3])))
    for i1,i2 in combinations(range(len(items)),2):
        v=items[i2][1]-items[i1][1]
        if np.linalg.norm(v)<0.02: continue
        for i,j in combinations(range(n),2):
            w=P[j]-P[i]
            if np.linalg.norm(w)<0.05: continue
            if perp(v,w)<1e-9:
                out.add(('perp',items[i1][0]+items[i2][0],V[i]+V[j]))
    # concyc: 2 Xs + 2 vertices hmm — expensive; skip for now
    return out

def scanfamily(gen,tag,n,need=8,tries=4000,seed=0):
    rng=np.random.RandomState(seed)
    worlds=[]
    for t in range(tries):
        P=gen(rng)
        if P is None: continue
        ok=True
        for i,j in combinations(range(n),2):
            if np.linalg.norm(P[i]-P[j])<0.08: ok=False;break
        if not ok: continue
        worlds.append(scanworld(P,n))
        if len(worlds)>=need: break
    if len(worlds)<need:
        print(tag,'only',len(worlds),'worlds',flush=True);return
    common=set.intersection(*worlds)
    print(tag,'worlds',len(worlds),'common hits:',len(common),flush=True)
    for c in sorted(common)[:12]: print(' ',tag,c,flush=True)

# ---- constructive coupled families ----

def gen_pent_cross1(rng):
    """pentagon: E determined as coupling: AE∥BD and DE∥AC hmm — wait — E = intersection of line through A parallel BD and line through D parallel AC — E coupled to all. Then conditions: AE∥BD, DE∥AC (2 parallelisms). scan."""
    A=np.array([0.,0.]);B=np.array([1.,0.])
    C=np.array([rng.rand()*1.4,0.5+rng.rand()])
    D=np.array([rng.rand()*1.4-0.2,0.4+rng.rand()*1.2])
    d1=B-D; d2=A-C
    if abs(np.cross(d1,d2))<0.05: return None
    X=lineX(A,A+d1,D,D+d2)
    if X is None: return None
    E=X
    return np.array([A,B,C,D,E])

def gen_pent_cross2(rng):
    """pentagon: AE∥BD and CE=CB hmm — E on line through A ∥ BD with metric coupling: |CE|=|CB|."""
    A=np.array([0.,0.]);B=np.array([1.,0.])
    C=np.array([rng.rand()*1.4,0.5+rng.rand()])
    D=np.array([rng.rand()*1.4-0.2,0.4+rng.rand()*1.2])
    d1=(B-D)/np.linalg.norm(B-D)
    # line through A direction d1: points A+s d1. need |C-(A+s d1)|=|CB| hmm — solve quadratic
    r=np.linalg.norm(C-B)
    # (A+s d1 - C)^2 = r^2 → s^2 + 2s d1·(A-C) + |A-C|^2 - r^2 = 0
    ac=A-C
    bq=2*(d1@ac); cq=ac@ac-r*r
    disc=bq*bq-4*cq
    if disc<0: return None
    s=(-bq+np.sqrt(disc))/2
    if abs(s)<0.15: s=(-bq-np.sqrt(disc))/2
    if abs(s)<0.15: return None
    E=A+s*d1
    return np.array([A,B,C,D,E])

def gen_hex_cross1(rng):
    """hexagon: F coupled: AF∥BE and DF∥CE hmm — hmm F = intersection."""
    A=np.array([0.,0.]);B=np.array([1.,0.])
    C=np.array([rng.rand()*1.4,0.5+rng.rand()])
    D=np.array([rng.rand()*1.4-0.2,0.4+rng.rand()*1.4])
    E=np.array([rng.rand()*1.6-0.3,rng.rand()*1.4-0.4])
    d1=B-E;d2=C-E
    if abs(np.cross(d1,d2))<0.05: return None
    X=lineX(A,A+d1,D,D+d2)
    if X is None: return None
    return np.array([A,B,C,D,E,X])

if __name__=='__main__':
    scanfamily(gen_pent_cross1,'pentAE∥BD+DE∥AC',5,seed=10)
    scanfamily(gen_pent_cross2,'pentAE∥BD+CE=CB',5,seed=11)
    scanfamily(gen_hex_cross1,'hexAF∥BE+DF∥CE',6,seed=12)
