import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2

def scan(nq=10):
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
    reps_noQ=[r for r in reps if 'Q' not in r]
    def depth1(seeds):
        pts={}
        for i,l1 in enumerate(reps_noQ):
            for l2 in reps_noQ[i+1:]:
                if set(l1)&set(l2): continue
                P=lineX(seeds[l1[0]],seeds[l1[1]],seeds[l2[0]],seeds[l2[1]])
                if P is not None and np.all(np.isfinite(P)) and np.linalg.norm(P)<1e4:
                    pts[(l1,l2)]=P
        return pts
    d1=[depth1(s) for s in quadlist]
    keys=set(d1[0].keys())
    for d in d1[1:]: keys&=set(d.keys())
    keys=sorted(keys)
    def coincident(k):
        for qi in range(nq):
            for nm in names:
                if np.linalg.norm(d1[qi][k]-quadlist[qi][nm])<1e-6:
                    return nm
        return None
    clean=[k for k in keys if coincident(k) is None]
    print('polar depth1 clean:',len(clean))
    # DEPTH-2 coupled: Y = intersection of line Q-X (X polar-depth1) with polar line l
    # test incidences of Y with seeds and Q
    hits=[]
    sample=clean[:120]
    for k in sample:
        for l3 in reps_noQ[:60]:
            # skip if l3 is construction line of k
            if l3 in (k[0],k[1]): continue
            devs=[]
            ys=[]
            ok=True
            for qi in range(nq):
                seeds=quadlist[qi]
                X=d1[qi][k]
                Q=seeds['Q']
                if np.linalg.norm(X-Q)<1e-6: ok=False;break
                Y=lineX(Q,X,seeds[l3[0]],seeds[l3[1]])
                if Y is None or not np.all(np.isfinite(Y)): ok=False;break
                ys.append(Y)
            if not ok: continue
            # test: Y collinear with two seeds
            for s1,s2 in combinations(names,2):
                if 'Q' in (s1,s2): continue
                devs=[coll3v(quadlist[qi][s1],quadlist[qi][s2],ys[qi]) for qi in range(nq)]
                if max(devs)<1e-9:
                    hits.append(('coll2',k,l3,s1,s2,max(devs)))
    print('depth-2 coupled collinear hits:',len(hits))
    seen=set()
    for h in hits[:15]:
        print('  Y(Q-X(',h[1][0],'x',h[1][1],') x line',h[2],') on line',h[3],h[4],f'{h[5]:.0e}')

scan()
