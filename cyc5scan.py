import numpy as np
from bicen_mega import build_bicen
from bwcore import curvi_incircle
from itertools import combinations
from collections import defaultdict

def circle3(A,B,C):
    ax,ay=A;bx,by=B;cx,cy=C
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<1e-12: return None
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    c=np.array([ux,uy]);return c,np.linalg.norm(c-A)

def oncir(P,c,r):
    if c is None: return 99
    return abs(np.linalg.norm(P-c)-r)/max(r,1e-9)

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

def pool_of(V,g):
    p={}
    for k in 'ABCDEF':
        if V.get(k) is not None: p[k]=V[k]
    for k in ('O','I','P','Q'):
        if V.get(k) is not None: p[k]=V[k]
    for kk,v in g.items():
        if v is not None: p[kk]=v
    return {k:v for k,v in p.items() if v is not None and np.all(np.isfinite(v))}

OMEGA_SET=set('ABCD')|{'omAB','omBC','omCD','omDA'}
def valid_quint(qt):
    s=set(qt)
    if len(s&OMEGA_SET)>=3: return False  # 3+ points on Omega force circle=Omega; rest trivial/never
    return True

def scan_worlds(worlds):
    scan=defaultdict(list)
    for p in worlds:
        keys=sorted(p)
        for qt in combinations(keys,5):
            if not valid_quint(qt): continue
            pts=[p[k] for k in qt]
            cc=circle3(pts[0],pts[1],pts[2])
            if cc is None: continue
            c,r=cc
            if c is None or r>300: continue
            res=max(oncir(pts[3],c,r),oncir(pts[4],c,r))
            # degenerate: nearly collinear first triple inflates radius; require r<50
            if r<50 and np.isfinite(res):
                scan[qt].append(res)
    return scan

if __name__=='__main__':
    import sys
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 11
    rng=np.random.RandomState(seed)
    quads=[]
    while len(quads)<20:
        V=build_bicen(rng)
        if V: quads.append(V)
    worlds=[]
    for V in quads:
        g=gather(V)
        if len(g)<16: continue
        worlds.append(pool_of(V,g))
    print('worlds:',len(worlds))
    scan=scan_worlds(worlds)
    hits=[]
    for qt,rs in scan.items():
        if len(rs)>=15:
            mx=max(rs)
            if mx<1e-8: hits.append(('EXACT',mx,qt,len(rs)))
    print('concyc5 hits:',len(hits))
    for h in sorted(hits,key=lambda x:x[1])[:50]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3])
