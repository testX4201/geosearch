"""scanworld with shared-parent-line filters on all relations."""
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
        nm1,nm2=items[i1][0],items[i2][0]
        l1,l2=lk[nm1],lk[nm2]
        if set(l1)&set(l2): continue  # segment is a parent line — trivial
        v=items[i2][1]-items[i1][1]
        if np.linalg.norm(v)<0.02: continue
        for i,j in combinations(range(n),2):
            w=P[j]-P[i]
            if np.linalg.norm(w)<0.05: continue
            if perp(v,w)<1e-9:
                out.add(('perp',nm1+','+nm2,V[i]+V[j]))
            if para(v,w)<1e-9:
                out.add(('para',nm1+','+nm2,V[i]+V[j]))
        for i,j in combinations(range(n),2):
            cc,r=circle3(P[i],P[j],items[i1][1])
            if cc is None or r<0.03 or r>200: continue
            x1,x2=items[i1][1],items[i2][1]
            if min(np.linalg.norm(x1-P[i]),np.linalg.norm(x1-P[j]),np.linalg.norm(x2-P[i]),np.linalg.norm(x2-P[j]),np.linalg.norm(x1-x2))<0.03: continue
            if oncir(x2,cc,r)<1e-9:
                out.add(('concyc',items[i1][0]+','+items[i2][0],V[i]+V[j]))
    return out
