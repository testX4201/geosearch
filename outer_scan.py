"""Outer/secondary-branch curvilinear circles in CYCLIC quads — never-scanned nonlinear objects.
Scan concyc4/5 over inner+outer curvi objects + incenter/touchpoint pool, funnel method."""
import numpy as np
from bwcore import lineX, foot
from controls import randcyc_world, build_cyclic_pool
from funnel_scan import circle3, oncir, colarea
from itertools import combinations
from collections import defaultdict
import sys

def curvi_all(A,B,C,D,quad_pts):
    """ALL solutions of circle tangent to lines AC,BD internally tangent to unit circle."""
    P=lineX(quad_pts[0],quad_pts[2],quad_pts[1],quad_pts[3])
    if P is None: return []
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        if n<1e-13: return None
        return np.array([a/n,b/n,c/n])
    Aq,Bq,Cq,Dq=quad_pts
    l1=lnform(Aq,Cq);l2=lnform(Bq,Dq)
    if l1 is None or l2 is None: return []
    out=[]
    for sgn in (1,-1):
        bis=(l1-sgn*l2)
        nrm=np.hypot(bis[0],bis[1])
        if nrm<1e-12: continue
        p0=np.array([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=np.array([-bis[1],bis[0]])/nrm
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        pd=p0@d;p2=p0@p0
        for s2 in (1,-1):
            qa=1-g1*g1
            qb=2*pd+2*s2*g1-2*g0*g1
            qc2=p2-1+2*s2*g0-g0*g0
            if abs(qa)<1e-12:
                if abs(qb)<1e-12: continue
                rts=[-qc2/qb]
            else:
                disc=qb*qb-4*qa*qc2
                if disc<0: continue
                sq=np.sqrt(max(disc,0))
                rts=[(-qb+sq)/(2*qa),(-qb-sq)/(2*qa)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<1e-9 or r>2: continue
                if abs(np.linalg.norm(c)-(1-r))>1e-6: continue
                cn=np.linalg.norm(c)
                tom=c/cn if cn>1e-12 else None
                out.append({'center':c,'r':r,'tAC':foot(c,Aq,Cq),'tBD':foot(c,Bq,Dq),'tOm':tom,'ang':np.arctan2(tom[1],tom[0]) if tom is not None else None})
    return out

def classify(sols,A,B):
    """sort solutions by tangency angle proximity to minor vs major arc midpoint of AB."""
    if not sols: return None,None
    abmid=(A+B)/2
    n=np.linalg.norm(abmid)
    if n<1e-9: return None,None
    minor=abmid/n
    major=-minor
    def dist(pt,x): return np.linalg.norm(pt-x) if pt is not None else 99
    inner=min(sols,key=lambda s: dist(s['tOm'],minor))
    outer=min(sols,key=lambda s: dist(s['tOm'],major))
    return inner,outer

def build_pool_ext(A,B,C,D):
    """cyclic pool + inner/outer curvi objects for all 4 wedges."""
    p=build_cyclic_pool(A,B,C,D)
    for wedge,(X,Y) in {'AB':(A,B),'BC':(B,C),'CD':(C,D),'DA':(D,A)}.items():
        sols=curvi_all(X,Y,C,D,[A,B,C,D])
        inner,outer=classify(sols,X,Y)
        for tag,s in (('i',inner),('o',outer)):
            if s:
                p[tag+'c'+wedge]=s['center']
                if s['tOm'] is not None: p[tag+'om'+wedge]=s['tOm']
                if s['tAC'] is not None: p[tag+'l1'+wedge]=s['tAC']
                if s['tBD'] is not None: p[tag+'l2'+wedge]=s['tBD']
    return {k:v for k,v in p.items() if v is not None and isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))}

OMEGA_BASE=set('ABCD')
def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 3
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<14:
        q=randcyc_world(rng)
        try: p=build_pool_ext(*q)
        except Exception: continue
        if sum(1 for k in p if k.startswith('o'))>=12: worlds.append(p)
    print('worlds:',len(worlds),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        cc=circle3(pts[0],pts[1],pts[2])
        if cc is None or cc[0] is None: return None
        c,r=cc
        if r<0.02 or r>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c,r) for x in pts[3:])
    def outercount(qt): return sum(1 for k in qt if k.startswith('o'))
    def omega3(qt):
        onom=set()
        for w in ('AB','BC','CD','DA'):
            onom.add('om'+w);onom.add('iom'+w);onom.add('oom'+w)
        return len([k for k in qt if k in OMEGA_BASE or k in onom])
    p0=worlds[0]
    keys=sorted(p0)
    for SIZE in (4,5):
        cands=[]
        for qt in combinations(keys,SIZE):
            if outercount(qt)<1: continue
            if omega3(qt)>=3: continue
            res=resn(p0,qt)
            if res is not None and res<3e-5: cands.append(qt)
        print('stage1 size%d cands:'%SIZE,len(cands),flush=True)
        hits=[]
        for qt in cands:
            rs=[]
            for p in worlds:
                if any(k not in p for k in qt): break
                r=resn(p,qt)
                if r is None: break
                rs.append(r)
            else:
                mx=max(rs)
                if mx<1e-8: hits.append(('EXACT%d'%SIZE,mx,qt,len(rs)))
        print('CONFIRMED size%d:'%SIZE,len(hits),flush=True)
        for h in sorted(hits,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],'n%d'%h[3],flush=True)

if __name__=='__main__':
    main()
