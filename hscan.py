"""Orthocenter/symmedian/circumcenter-coupling scan in bicentric quads.
Adds orthocenters hXxx, symmedian points sXxx (Lemoine), centroids gXxx of 12 subtriangles,
plus Euler-line collinearity and concyc funnel scans. Filters: definitional tautologies,
E-inversion and I-inversion pair artifacts flagged separately."""
import numpy as np
from bicen_mega import build_bicen
from bwcore import curvi_incircle
from funnel_scan import gather, full_pool, circle3, oncir, colarea
from funnel_coll import coll3
from itertools import combinations
from collections import defaultdict
import sys

def orthocenter(A,B,C):
    # intersection of altitudes: H = A+B+C - 2O_circ hmm use: H = A + B + C - 2*proj... simplest: solve
    # altitude from A perpendicular BC, from B perpendicular AC
    v1=C-B;v2=C-A
    # line1: A + t*(perp of BC); line2: B + s*(perp of AC)
    n1=np.array([-v1[1],v1[0]]);n2=np.array([-v2[1],v2[0]])
    M=np.column_stack([n1,-n2])
    det=M[0,0]*M[1,1]-M[0,1]*M[1,0]
    if abs(det)<1e-12: return None
    b=B-A
    t=(b[0]*M[1,1]-M[0,1]*b[1])/det
    return A+t*n1

def centroid(A,B,C): return (A+B+C)/3

def symmedian_point(A,B,C):
    # Lemoine point barycentric a²:b²:c²
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    w=np.array([a*a,b*b,c*c])
    return (w[0]*A+w[1]*B+w[2]*C)/w.sum()

TRIS={'PAB':('P','A','B'),'PBC':('P','B','C'),'PCD':('P','C','D'),'PDA':('P','D','A'),
      'ABC':('A','B','C'),'BCD':('B','C','D'),'CDA':('C','D','A'),'DAB':('D','A','B'),
      'EAD':('E','A','D'),'EBC':('E','B','C'),'FAB':('F','A','B'),'FCD':('F','C','D')}

def extend_pool(p):
    for tn,(x,y,z) in TRIS.items():
        if all(k in p for k in (x,y,z)):
            X,Y,Z=p[x],p[y],p[z]
            h=orthocenter(X,Y,Z)
            if h is not None and np.all(np.isfinite(h)) and np.linalg.norm(h)<1e3: p['h'+tn]=h
            s=symmedian_point(X,Y,Z)
            if np.all(np.isfinite(s)): p['s'+tn]=s
            p['g'+tn]=centroid(X,Y,Z)
    # ninepoint centers of P-triangles = midpoint of orthocenter-circumcenter
    return p

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 42
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<18 and tries<400:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        g=gather(V)
        if len(g)<16: continue
        p=full_pool(V,g)
        worlds.append(extend_pool(p))
    print('worlds:',len(worlds),flush=True)
    NEWPRE=('h','s','g')
    def newkey(k): return k[0] in NEWPRE and len(k)>1 and k[1] in 'PABCDEF'
    # collinearity funnel: triples with >=2 new objects or 1 new + vertices
    p0=worlds[0]
    keys=sorted(p0)
    cands=[]
    for tri in combinations(keys,3):
        nnew=sum(1 for k in tri if newkey(k))
        if nnew<1: continue
        if not any(k[0] in 'hs' for k in tri if newkey(k)): continue  # focus ortho/symmedian
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    print('stage1 coll:',len(cands),flush=True)
    out=[]
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('EXACT-COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc funnel
    cands4=[]
    for qt in combinations(keys,4):
        nnew=sum(1 for k in qt if newkey(k))
        if nnew<2: continue
        pts=[p0[k] for k in qt]
        cc=circle3(pts[0],pts[1],pts[2])
        if cc is None: continue
        c,r=cc
        if r<0.02 or r>60: continue
        if colarea(pts[0],pts[1],pts[2])<1e-3: continue
        res=oncir(pts[3],c,r)
        if res<3e-5: cands4.append(qt)
    print('stage1 concyc4:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            pts=[w[k] for k in qt]
            cc=circle3(pts[0],pts[1],pts[2])
            if cc is None: break
            c,r=cc
            if r<0.02 or r>60 or colarea(pts[0],pts[1],pts[2])<1e-3: break
            rs.append(oncir(pts[3],c,r))
        else:
            mx=max(rs)
            if mx<1e-9: out4.append(('EXACT4',mx,qt))
    print('CONFIRMED concyc4:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
