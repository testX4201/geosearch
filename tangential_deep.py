import numpy as np
from itertools import combinations
import sys
sys.path.insert(0,'.')
from tangential_scan import tangential_quad, lineX, circle3, circle_inter, build_seeds

def scan_depth1(nquads=10):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nquads:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    print('built',len(quadlist))
    names=list(quadlist[0].keys())
    # lines through seed pairs (skip pairs that are same-side trivial: keep all, dedupe later)
    pairs=list(combinations(names,2))
    # depth-1 points: intersection of line(pair1) with line(pair2)
    # to keep count manageable: lines through Q or I or P vs lines through other pairs
    anchor_pairs=[p for p in pairs if 'Q' in p or 'I' in p or 'P' in p]
    other_pairs=[p for p in pairs if p not in anchor_pairs]
    # candidate depth1: intersect anchor line with other line — requires 4 distinct seeds
    def depth1_points(seeds):
        pts={}
        for ap in anchor_pairs:
            for op in other_pairs:
                if set(ap)&set(op): continue
                P=lineX(seeds[ap[0]],seeds[ap[1]],seeds[op[0]],seeds[op[1]])
                if P is not None and np.all(np.isfinite(P)) and np.linalg.norm(P)<1e4:
                    pts[(ap,op)]=P
        return pts
    d1_all=[depth1_points(s) for s in quadlist]
    keys=set(d1_all[0].keys())
    for d in d1_all[1:]: keys&=set(d.keys())
    keys=sorted(keys)
    print('common depth-1 points:',len(keys))
    # TEST 1: collinearity of depth1 point with two seeds — scan for exact across quads
    hits=[]
    for k in keys:
        for s1,s2 in combinations(names,2):
            devs=[]
            for qi in range(len(quadlist)):
                seeds=quadlist[qi]
                P=d1_all[qi][k]
                v1=seeds[s2]-seeds[s1];v2=P-seeds[s1]
                n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
                if n1<1e-9 or n2<1e-9: devs=None;break
                devs.append(abs(np.cross(v1,v2))/n1/n2)
            if devs and max(devs)<1e-9:
                # exclude trivial: point constructed ON line s1s2 already
                if s1 in str(k) and s2 in str(k): continue
                hits.append((k,s1,s2,max(devs)))
    print('exact depth1-on-seed-line hits:',len(hits))
    for h in hits[:25]:
        print('  ',h[0],'on line',h[1],h[2],f'{h[3]:.1e}')
    return quadlist,d1_all,keys

if __name__=='__main__':
    scan_depth1()
