"""Funnel scan: concyc4/concyc5 over full bicentric pool + curvilinear objects,
restricted to tuples containing >=1 curvi object. Candidates found in seed quad at
loose threshold, confirmed across all quads at exact threshold."""
import numpy as np
from bicen_mega import build_bicen
from bwcore import curvi_incircle
from itertools import combinations
from collections import defaultdict
import sys

def circle3(A,B,C):
    ax,ay=A;bx,by=B;cx,cy=C
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<1e-12: return None
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    c=np.array([ux,uy]);return c,np.linalg.norm(c-A)

def oncir(P,c,r):
    return abs(np.linalg.norm(P-c)-r)/max(r,1e-9)

def colarea(A,B,C):
    return abs(np.cross(B-A,C-A))/2

def gather(V):
    A,B,C,D=V['A'],V['B'],V['C'],V['D']
    out={}
    for wedge,(X,Y) in {'AB':(A,B),'BC':(B,C),'CD':(C,D),'DA':(D,A)}.items():
        s=curvi_incircle(X,Y,C,D,[A,B,C,D])
        if s:
            out['c'+wedge]=s['center']
            out['om'+wedge]=s['tOm']
            out['l1'+wedge]=s['tAC']
            out['l2'+wedge]=s['tBD']
    return out

CURVI_PREFIXES=('cAB','cBC','cCD','cDA','omAB','omBC','omCD','omDA','l1AB','l1BC','l1CD','l1DA','l2AB','l2BC','l2CD','l2DA')
OMEGA_SET=set('ABCD')|{'omAB','omBC','omCD','omDA'}|{'mAB','mBC','mCD','mDA'}
DROP={'cABC','cABD'}  # Omega artifacts

def full_pool(V,g):
    p={}
    for k,v in V.items():
        if k in DROP or k=='_circs' or k=='rI': continue
        if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)):
            p[k]=v
    for kk,v in g.items():
        if v is not None and np.all(np.isfinite(v)): p[kk]=v
    return p

def valid(qt):
    s=set(qt)
    if len(s&OMEGA_SET)>=3: return False
    if not any(k in CURVI_PREFIXES for k in qt): return False
    return True

def quint_res(p,qt):
    pts=[p[k] for k in qt]
    cc=circle3(pts[0],pts[1],pts[2])
    if cc is None: return None
    c,r=cc
    if r<0.02 or r>60: return None
    # anti-degeneracy: first triple not nearly collinear
    if colarea(pts[0],pts[1],pts[2])<1e-3: return None
    return max(oncir(pts[3],c,r),oncir(pts[4],c,r)) if len(qt)==5 else oncir(pts[3],c,r)

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 42
    nq=int(sys.argv[2]) if len(sys.argv)>2 else 18
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<nq and tries<400:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        g=gather(V)
        if len(g)<16: continue
        worlds.append(full_pool(V,g))
    print('worlds:',len(worlds),flush=True)
    # funnel: scan quad 0 for small-residual candidates
    p0=worlds[0]
    keys=sorted(p0)
    cands4=[];cands5=[]
    for qt in combinations(keys,4):
        if not valid(qt): continue
        r=quint_res(p0,qt)
        if r is not None and r<1e-4: cands4.append(qt)
    print('stage1 concyc4 candidates:',len(cands4),flush=True)
    # confirm across worlds
    out=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            r=quint_res(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out.append(('EXACT4',mx,qt))
    print('CONFIRMED concyc4:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:40]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc5 funnel
    for qt in combinations(keys,5):
        if not valid(qt): continue
        r=quint_res(p0,qt)
        if r is not None and r<1e-4: cands5.append(qt)
    print('stage1 concyc5 candidates:',len(cands5),flush=True)
    out5=[]
    for qt in cands5:
        rs=[]
        for w in worlds:
            r=quint_res(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out5.append(('EXACT5',mx,qt))
    print('CONFIRMED concyc5:',len(out5),flush=True)
    for h in sorted(out5,key=lambda x:x[1])[:40]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
