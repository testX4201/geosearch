import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n2<1e-9: return 0.0
    if n1<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2

def scan(nq=10):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nq:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    print('quads built:',len(quadlist))
    names=list(quadlist[0].keys())
    seeds0=quadlist[0]
    # canonical distinct lines: cluster seed pairs by line coincidence
    pairs=list(combinations(names,2))
    def same_line_pts(P1,P2,P3,P4):
        return coll3v(P1,P2,P3)<1e-7 and coll3v(P1,P2,P4)<1e-7
    lines=[]  # list of (rep_pair, member_pairs)
    for pr in pairs:
        P1,P2=seeds0[pr[0]],seeds0[pr[1]]
        if np.linalg.norm(P2-P1)<1e-8: continue
        found=False
        for rep,members in lines:
            r1,r2=seeds0[rep[0]],seeds0[rep[1]]
            if same_line_pts(r1,r2,P1,P2):
                members.append(pr);found=True;break
        if not found:
            lines.append((pr,[pr]))
    print('distinct seed lines:',len(lines))
    # depth-1: intersections of distinct line pairs; exclude pairs sharing a seed (intersection is that seed)
    rep_pairs=[rep for rep,_ in lines]
    # keep only lines involving Q/I/P for one side of intersection
    qa=[r for r in rep_pairs if 'Q' in r or 'I' in r or 'P' in r]
    ob=[r for r in rep_pairs if r not in qa]
    def depth1(seeds):
        pts={}
        for ap in qa:
            for op in ob:
                if set(ap)&set(op): continue
                P=lineX(seeds[ap[0]],seeds[ap[1]],seeds[op[0]],seeds[op[1]])
                if P is not None and np.all(np.isfinite(P)) and np.linalg.norm(P)<1e4:
                    pts[(ap,op)]=P
        return pts
    d1=[depth1(s) for s in quadlist]
    keys=set(d1[0].keys())
    for d in d1[1:]: keys&=set(d.keys())
    keys=sorted(keys)
    print('common depth-1 points:',len(keys))
    # hits: depth1 point collinear with a seed-pair line, EXCLUDING: coincides with any seed, or target line = construction line
    hits=[]
    for k in keys:
        ap,op=k
        for rep in rep_pairs:
            devs=[]
            for qi in range(nq):
                seeds=quadlist[qi]
                P=d1[qi][k]
                devs.append(coll3v(seeds[rep[0]],seeds[rep[1]],P))
            if max(devs)<1e-9:
                # exclude if rep line == ap or op line
                r1,r2=seeds0[rep[0]],seeds0[rep[1]]
                same_ap=same_line_pts(r1,r2,seeds0[ap[0]],seeds0[ap[1]])
                same_op=same_line_pts(r1,r2,seeds0[op[0]],seeds0[op[1]])
                if same_ap or same_op: continue
                # exclude if X coincides with a seed point in all quads
                coinc=False
                for nm in names:
                    if all(np.linalg.norm(d1[qi][k]-quadlist[qi][nm])<1e-7 for qi in range(nq)):
                        coinc=True;break
                if coinc: continue
                hits.append((k,rep,max(devs)))
    print('NON-TRIVIAL hits:',len(hits))
    for h in hits[:25]:
        print('  X(',h[0][0],'x',h[0][1],') on line',h[1],f'{h[2]:.0e}')

scan()
