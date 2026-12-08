"""Depth-2 intersection-object scan: intersections of chords/lines connecting mixtilinear
objects with sides and cevian lines — genuinely nonlinear non-Omega objects."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, symmetric_tuple, lineX
from tri_mix_scan import norm_tri, build_tri_mix_pool

def build_inter_pool(A,B,C):
    p=build_tri_mix_pool(*((A,B,C)))
    # line families: sides, cevians through centers
    lines={}
    lines['BC']=(p['B'],p['C']);lines['AB']=(p['A'],p['B']);lines['AC']=(p['A'],p['C'])
    if 'I' in p:
        for v in 'ABC': lines['AI']=(p['A'],p['I'])
    # nonlinear object chords: mxB-mxC, mxB-mt2C type, mc-mc lines
    chordobjs=['mxA','mxB','mxC','mcA','mcB','mcC','mt1A','mt2A','mt1B','mt2B','mt1C','mt2C']
    avail=[k for k in chordobjs if k in p]
    chords={}
    for i,x in enumerate(avail):
        for y in avail[i+1:]:
            chords[x+y]=(p[x],p[y])
    # intersections: chord x side
    newpts={}
    for cn,(x1,x2) in chords.items():
        for ln,(y1,y2) in lines.items():
            z=lineX(x1,x2,y1,y2)
            if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<50:
                newpts['x'+cn[:8]+ln]=z
    # chord x chord intersections
    ckeys=list(chords)
    for i in range(len(ckeys)):
        for j in range(i+1,len(ckeys)):
            x1,x2=chords[ckeys[i]];y1,y2=chords[ckeys[j]]
            z=lineX(x1,x2,y1,y2)
            if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<50:
                newpts['z'+ckeys[i][:5]+ckeys[j][:5]]=z
    p.update(newpts)
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v))}

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<12:
        q=norm_tri(rng)
        p=build_inter_pool(*q)
        if len(p)>60: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    p0=worlds[0]
    keys=sorted(p0)
    INTER=[k for k in keys if k.startswith('x') or k.startswith('z')]
    def onomega(k): return k in set('ABC') or k.startswith('mx')
    def ocount(qt): return len([k for k in qt if onomega(k)])
    # collinear: symmetric triples with >=1 intersection object — note: triples containing the two
    # defining endpoints trivially collinear — can't easily filter all; rely on kill-analysis
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple(tri): continue
        if not any(k in INTER for k in tri): continue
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
    for h in sorted(out,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc4 symmetric with >=2 intersection objects
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple(qt): continue
        if sum(1 for k in qt if k in INTER)<2: continue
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
    for h in sorted(out4,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
