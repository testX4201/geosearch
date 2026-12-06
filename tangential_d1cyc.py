import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2

def scan(nq=8):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nq:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    names=list(quadlist[0].keys())
    seeds0=quadlist[0]
    pairs=list(combinations(names,2))
    # distinct lines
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
    # all depth-1 intersections of distinct lines (not just anchored)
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
    # concyclic scan: depth1 point + Q + 2 seeds
    def concyc_dev(P1,P2,P3,P4):
        ctr,r=circle3(P1,P2,P3)
        if ctr is None: return 1.0
        return abs(np.linalg.norm(P4-ctr)-r)/max(r,1e-9)
    hits=[]
    sample_keys=keys[:350]
    for k in sample_keys:
        for s1,s2 in combinations(names,2):
            devs=[]
            for qi in range(nq):
                Q=quadlist[qi]['Q']
                P=d1[qi][k]
                devs.append(concyc_dev(Q,quadlist[qi][s1],quadlist[qi][s2],P))
            if max(devs)<1e-8:
                hits.append((k,s1,s2,max(devs)))
    print('Q-concyclic depth1 hits:',len(hits))
    for h in hits[:20]:
        print('  X(',h[0][0],'x',h[0][1],') concyclic with Q,',h[1],h[2],f'{h[3]:.0e}')
    # collinearity: depth1 point + Q + seed
    hits2=[]
    for k in sample_keys:
        for s1 in names:
            devs=[]
            for qi in range(nq):
                Q=quadlist[qi]['Q']
                P=d1[qi][k]
                devs.append(coll3v(Q,quadlist[qi][s1],P))
            if max(devs)<1e-9:
                hits2.append((k,s1,max(devs)))
    print('Q-collinear depth1 hits:',len(hits2))
    for h in hits2[:20]:
        print('  X(',h[0][0],'x',h[0][1],') collinear with Q and',h[1],f'{h[2]:.0e}')

scan()
