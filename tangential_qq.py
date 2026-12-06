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
    print('clean polar depth1:',len(clean))
    # seed-extended point set: seeds + clean depth1 — test Q collinear with ANY pair (seed or depth1)
    hits=[]
    # pair types: (seed, depth1)
    for k in clean[:200]:
        for s1 in names:
            if s1=='Q': continue
            devs=[]
            for qi in range(nq):
                Q=quadlist[qi]['Q']
                X=d1[qi][k]
                S=quadlist[qi][s1]
                if np.linalg.norm(X-S)<1e-6 or np.linalg.norm(X-Q)<1e-6: devs.append(1.0);continue
                devs.append(coll3v(X,S,Q))
            if max(devs)<1e-9:
                hits.append(('Q-seed-d1',k,s1,max(devs)))
    print('Q on line(seed, depth1) hits:',len(hits))
    for h in hits[:12]:
        print('  X(',h[1][0],'x',h[1][1],'), seed',h[2],', Q collinear',f'{h[3]:.0e}')
    # pair type: (depth1, depth1)
    hits2=[]
    for i,k1 in enumerate(clean[:120]):
        for k2 in clean[i+1:120]:
            devs=[]
            bad=False
            for qi in range(nq):
                Q=quadlist[qi]['Q']
                X1=d1[qi][k1];X2=d1[qi][k2]
                if np.linalg.norm(X1-X2)<1e-6 or np.linalg.norm(X1-Q)<1e-6: bad=True;break
                devs.append(coll3v(X1,X2,Q))
            if not bad and max(devs)<1e-9:
                hits2.append((k1,k2,max(devs)))
    print('Q on line(depth1, depth1) hits:',len(hits2))
    for h in hits2[:12]:
        print('  X1(',h[0][0],'x',h[0][1],') X2(',h[1][0],'x',h[1][1],') Q collinear',f'{h[2]:.0e}')

scan()
