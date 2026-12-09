"""Deeper scanworld: X-objects + triangle centers + midpoints; collinearity, concyc, perp/para, concurrency."""
import numpy as np
from itertools import combinations
from collections import Counter
from nc_hex import lineX, coll3, circle3, oncir, perp, para

def circumcenter(a,b,c):
    return circle3(a,b,c)

def scanworld3(P,n):
    V='ABCDEF'[:n]
    pts={V[i]:P[i] for i in range(n)}
    # lines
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
    # centers of vertex triples (circumcenters) — label O+abc
    for tri in combinations(range(n),3):
        nm='O'+''.join(V[q] for q in tri)
        cc,r=circle3(P[tri[0]],P[tri[1]],P[tri[2]])
        if cc is not None and np.linalg.norm(cc)<80 and 0.03<r<200:
            Xs[nm]=cc;lk[nm]=()
    objs=list(Xs.items())
    out=set()
    def lkey(nm):
        return lk.get(nm,())
    # collinearity triples
    for i1,i2,i3 in combinations(range(len(objs)),3):
        n1,n2,n3=objs[i1][0],objs[i2][0],objs[i3][0]
        lset=[lkey(n1),lkey(n2),lkey(n3)]
        flat=[l for pr in lset for l in pr]
        if flat:
            cnt=Counter(flat)
            if max(cnt.values())>=2: continue
        if n1.startswith('O') and n2.startswith('O') and n3.startswith('O'):
            vs1,vs2,vs3=set(n1[1:]),set(n2[1:]),set(n3[1:])
            pairshare=False
            for ch1 in 'ABCDEF':
                for ch2 in 'ABCDEF':
                    if ch1>=ch2: continue
                    if all(ch1 in vs and ch2 in vs for vs in (vs1,vs2,vs3)): pairshare=True
            if pairshare: continue
        if coll3(objs[i1][1],objs[i2][1],objs[i3][1])<1e-9:
            out.add(('coll3',)+tuple(sorted([n1,n2,n3])))
    # perp/para segments between obj pairs vs vertex segments
    for i1,i2 in combinations(range(len(objs)),2):
        nm1,nm2=objs[i1][0],objs[i2][0]
        if set(lkey(nm1))&set(lkey(nm2)) and lkey(nm1) and lkey(nm2): continue
        v=objs[i2][1]-objs[i1][1]
        if np.linalg.norm(v)<0.02: continue
        for i,j in combinations(range(n),2):
            w=P[j]-P[i]
            if np.linalg.norm(w)<0.05: continue
            if perp(v,w)<1e-9:
                out.add(('perp',nm1+','+nm2,V[i]+V[j]))
            elif para(v,w)<1e-9:
                out.add(('para',nm1+','+nm2,V[i]+V[j]))
    # concyc: 2 objs + 2 vertices hmm — skip perp-input-tautology prone; keep but tag
    for i1,i2 in combinations(range(len(objs)),2):
        x1,x2=objs[i1][1],objs[i2][1]
        if np.linalg.norm(x1-x2)<0.03: continue
        for i,j in combinations(range(n),2):
            cc,r=circle3(P[i],P[j],x1)
            if cc is None or r<0.03 or r>200: continue
            if min(np.linalg.norm(x1-P[i]),np.linalg.norm(x1-P[j]),np.linalg.norm(x2-P[i]),np.linalg.norm(x2-P[j]))<0.03: continue
            if oncir(x2,cc,r)<1e-9:
                out.add(('concyc',objs[i1][0]+','+objs[i2][0],V[i]+V[j]))
    # concurrency: line through obj pair hmm — expensive; sample: lines (Vi,Xk) concurrent triples
    # skip for now
    return out
