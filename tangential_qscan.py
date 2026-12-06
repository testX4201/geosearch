import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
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
    # depth1: all line intersections EXCLUDING lines through Q (we want to test Q against polar-world points)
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
    print('polar-world depth1 points:',len(keys))
    def coincident(k):
        for qi in range(nq):
            for nm in names:
                if np.linalg.norm(d1[qi][k]-quadlist[qi][nm])<1e-6:
                    return nm
        return None
    clean=[k for k in keys if coincident(k) is None]
    print('non-coincident:',len(clean))
    # TEST 1: Q, X, seed collinear (X depth1 polar-world point, seed any)
    hits=[]
    for k in clean:
        for s1 in names:
            if s1=='Q': continue
            devs=[]
            for qi in range(nq):
                Q=quadlist[qi]['Q'];X=d1[qi][k];S=quadlist[qi][s1]
                if np.linalg.norm(X-Q)<1e-6 or np.linalg.norm(S-Q)<1e-6: devs.append(1.0);continue
                devs.append(coll3v(Q,S,X))
            if max(devs)<1e-9:
                hits.append(('collQ',k,s1,max(devs)))
    print('Q-X-seed collinear hits:',len(hits))
    for h in hits[:15]:
        print('  X(',h[1][0],'x',h[1][1],') collinear Q,',h[2],f'{h[3]:.0e}')
    # TEST 2: Q, X concyclic with 2 seeds (touchpoints especially)
    def concyc_dev(P1,P2,P3,P4):
        ctr,r=circle3(P1,P2,P3)
        if ctr is None or r<1e-9: return 1.0
        return abs(np.linalg.norm(P4-ctr)-r)/r
    hits2=[]
    for k in clean:
        for s1,s2 in combinations([n for n in names if n!='Q'],2):
            devs=[]
            for qi in range(nq):
                Q=quadlist[qi]['Q'];X=d1[qi][k]
                devs.append(concyc_dev(Q,quadlist[qi][s1],quadlist[qi][s2],X))
            if max(devs)<1e-8:
                hits2.append((k,s1,s2,max(devs)))
    print('Q-X-concyclic hits:',len(hits2))
    for h in hits2[:15]:
        print('  X(',h[0][0],'x',h[0][1],') concyclic Q,',h[1],h[2],f'{h[3]:.0e}')

scan()
