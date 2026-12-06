import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def angdev(P1,P2,P3):
    # sin of angle at P2 between rays to P1,P3 — robust unless coincidence
    v1=P1-P2;v2=P3-P2
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-7 or n2<1e-7: return 1.0
    return abs(np.cross(v1,v2))/n1/n2

def scan(nq=12):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nq:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.45 or max(gaps)>3.2: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    names=list(quadlist[0].keys())
    seeds0=quadlist[0]
    pairs=list(combinations(names,2))
    def coll3v(P1,P2,P3):
        v1=P2-P1;v2=P3-P1
        n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
        if n1<1e-9 or n2<1e-9: return 0.0
        return abs(np.cross(v1,v2))/n1/n2
    def same_line_pts(P1,P2,P3,P4):
        return coll3v(P1,P2,P3)<1e-7 and coll3v(P1,P2,P4)<1e-7
    lines=[]
    for pr in pairs:
        P1,P2=seeds0[pr[0]],seeds0[pr[1]]
        if np.linalg.norm(P2-P1)<1e-8: continue
        found=False
        for rep,members in lines:
            r1,r2=seeds0[rep[0]],seeds0[rep[1]]
            if same_line_pts(r1,r2,P1,P2):
                members.append(pr);found=True;break
        if not found: lines.append((pr,[pr]))
    reps=[r for r,_ in lines]
    def depth1(seeds):
        pts={}
        for i,l1 in enumerate(reps):
            for l2 in reps[i+1:]:
                if set(l1)&set(l2): continue
                P=lineX(seeds[l1[0]],seeds[l1[1]],seeds[l2[0]],seeds[l2[1]])
                if P is not None and np.all(np.isfinite(P)) and np.linalg.norm(P)<1e4:
                    pts[(l1,l2)]=P
        return pts
    d1=[depth1(s) for s in quadlist]
    keys=set(d1[0].keys())
    for d in d1[1:]: keys&=set(d.keys())
    keys=sorted(keys)
    print('common depth1:',len(keys))
    # robust filters: X must not coincide with any seed in ANY quad
    def coincident(k):
        for qi in range(nq):
            for nm in names:
                if np.linalg.norm(d1[qi][k]-quadlist[qi][nm])<1e-6:
                    return nm
        return None
    clean=[k for k in keys if coincident(k) is None]
    print('non-coincident depth1:',len(clean))
    # TEST: concurrency — three lines meeting at depth1 point beyond its two construction lines
    # for each depth1 point X(l1,l2): scan third line l3 (rep) passing through X in all quads
    hits=[]
    for k in clean:
        l1,l2=k
        for l3 in reps:
            if set(l3)&set(l1) or set(l3)&set(l2): continue
            devs=[]
            ok=True
            for qi in range(nq):
                seeds=quadlist[qi]
                X=d1[qi][k]
                # distance-to-line l3 normalized by line segment length between the two seeds
                P1,P2=seeds[l3[0]],seeds[l3[1]]
                v=P2-P1;nv=np.linalg.norm(v)
                if nv<1e-9: ok=False;break
                devs.append(abs(np.cross(X-P1,v))/nv/np.linalg.norm(X-P1) if np.linalg.norm(X-P1)>1e-7 else (0.0 if abs(np.cross(X-P1,v))/nv<1e-9 else 1.0))
            if ok and max(devs)<1e-9:
                hits.append((k,l3,max(devs)))
    print('depth1-point-on-THIRD-line hits:',len(hits))
    for h in hits[:20]:
        print('  X(',h[0][0],'x',h[0][1],') also on line',h[1],f'{h[2]:.0e}')

scan()
