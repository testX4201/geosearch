"""Generic constrained-pentagon/hexagon solver-scan: minimize constraint residuals, scan incidences."""
import numpy as np
from itertools import combinations
from scipy.optimize import least_squares
from nc_hex import lineX, coll3, circle3, oncir, perp, para

def P5(z):
    return z.reshape(5,2)
def P6(z):
    return z.reshape(6,2)

def d2(a,b): return (a-b)@(a-b)
def dist(a,b): return np.linalg.norm(a-b)

def residuals_poly(P,names):
    """names: list of constraint tuples:
    ('eq', 'AC','BD') equal lengths; ('para','AB','DE') parallel; ('perp','AB','DE') perpendicular.
    names indexed by letters A..F mapped into P rows."""
    V='ABCDEF'
    r=[]
    for c in names:
        if c[0]=='eq':
            r.append(d2(P[V.index(c[1][0])],P[V.index(c[1][1])])-d2(P[V.index(c[2][0])],P[V.index(c[2][1])]))
        elif c[0] in ('para','perp'):
            v1=P[V.index(c[1][0])]-P[V.index(c[1][1])]
            v2=P[V.index(c[2][0])]-P[V.index(c[2][1])]
            if c[0]=='para': r.append(np.cross(v1,v2))
            else: r.append(v1@v2)
    return np.array(r)

def solve_poly(n,conds,rng,tries=25):
    """find one polygon satisfying conds; pin A=(0,0),B=(1,0) by eliminating 4 dof: parametrize remaining verts."""
    V='ABCDEF'
    def unpack(z):
        P=np.zeros((n,2))
        P[0]=[0,0];P[1]=[1,0]
        idx=0
        for i in range(2,n):
            P[i]=z[idx:idx+2];idx+=2
        return P
    for t in range(tries):
        z0=(rng.rand((n-2)*2)*2.2-0.4)
        # ensure Cy positive-ish for nondegeneracy
        z0[1]=abs(z0[1])+0.5
        sol=least_squares(lambda z: residuals_poly(unpack(z),conds),z0,method='trf',max_nfev=400)
        P=unpack(sol.x)
        res=np.abs(residuals_poly(P,conds)).max()
        if res<1e-9:
            if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<0.1: continue
            scale=np.linalg.norm(P,axis=1).max()
            if scale>80: continue
            return P,res
    return None,9

def scan_objs(P,n,tag,hits,rng_scan=None):
    """scan incidence relations among vertices + diagonal intersection objects; return hit keys."""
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
            if X is not None and np.linalg.norm(X)<60:
                nm='X'+''.join(V[q] for q in k1+k2)
                Xs[nm]=X;lk[nm]=(k1,k2)
    out=[]
    items=list(Xs.items())
    from collections import Counter
    for i1,i2,i3 in combinations(range(len(items)),3):
        n1,n2,n3=items[i1][0],items[i2][0],items[i3][0]
        l1,l2,l3=lk[n1],lk[n2],lk[n3]
        cnt=Counter([l1[0],l1[1],l2[0],l2[1],l3[0],l3[1]])
        if max(cnt.values())>=2: continue
        r=coll3(items[i1][1],items[i2][1],items[i3][1])
        if r<1e-9:
            out.append(('coll3',)+tuple(sorted([n1,n2,n3])))
    # perp: XaXb perpendicular ViVj and XaXb perp XcXd
    for i1,i2 in combinations(range(len(items)),2):
        v=items[i1][1]-items[i2][1]
        if np.linalg.norm(v)<0.02: continue
        for i,j in combinations(range(n),2):
            w=P[j]-P[i]
            if perp(v,w)<1e-9:
                out.append(('perp',tuple(sorted([items[i1][0],items[i2][0]])),V[i]+V[j]))
    return out, Xs, lk
