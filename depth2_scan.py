"""Depth-2 chord-chain scan: second intersections of lines (mixtilinear touchpoint, center X)
with Omega, scanned for B-C-symmetric incidences."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, symmetric_tuple
from tri_mix_scan import norm_tri, build_tri_mix_pool

def second_inter(P,Q):
    if P is None or Q is None: return None
    v=Q-P
    aa=v@v
    if aa<1e-14: return None
    bb=2*P@v;cc=P@P-1
    disc=bb*bb-4*aa*cc
    if disc<0: return None
    sq=np.sqrt(disc)
    r1,r2=(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)
    # pick the intersection that is NOT P
    for t in (r1,r2):
        if abs(t)>1e-8: return P+t*v
    return P+r1*v

def build_depth2_pool(A,B,C):
    p=build_tri_mix_pool(A,B,C)
    centers=['H','O','K','G','N','Ma']
    for vtx in 'ABC':
        mx=p.get('mx'+vtx)
        if mx is None: continue
        for cn in centers:
            if cn not in p: continue
            s=second_inter(mx,p[cn])
            if s is not None: p['d'+cn+vtx]=s
        # cross lines: mxV with mixtilinear centers of other vertices
        for vtx2 in 'ABC':
            if vtx2==vtx: continue
            mc=p.get('mc'+vtx2)
            if mc is not None:
                s=second_inter(mx,mc)
                if s is not None: p['dc'+vtx+vtx2]=s
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<1e4}

OMEGA_BASE=set('ABC')
def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<12:
        q=norm_tri(rng)
        p=build_depth2_pool(*q)
        if len(p)>50: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    p0=worlds[0]
    keys=sorted(p0)
    DEPTH2=[k for k in keys if k.startswith('d')]
    def onomega(k):
        if k in OMEGA_BASE: return True
        if k.startswith('d'): return True
        if k.startswith('mx'): return True
        return False
    OMS=set(k for k in keys if onomega(k))
    def ocount(qt): return len([k for k in qt if k in OMS])
    # collinear triples: symmetric, at least one depth2 object
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple(tri): continue
        if not any(k in DEPTH2 for k in tri): continue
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
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc quadruples: symmetric, at least 2 depth2 objects, not all-touchpoint
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple(qt): continue
        if sum(1 for k in qt if k in DEPTH2)<2: continue
        if ocount(qt)>=3: continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    print('stage1 concyc:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out4.append(('CONCYC',mx,qt))
    print('CONFIRMED concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
