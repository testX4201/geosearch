import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds

def build_quads(n,seed0=42):
    rng=np.random.RandomState(seed0)
    quadlist=[]
    while len(quadlist)<n:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    return quadlist

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2

def scan():
    quadlist=build_quads(10)
    names=list(quadlist[0].keys())
    pairs=list(combinations(names,2))
    anchor_pairs=[p for p in pairs if 'Q' in p or 'I' in p or 'P' in p]
    other_pairs=[p for p in pairs if 'Q' not in p and 'I' not in p and 'P' not in p]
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
    def same_line(seeds,pairA,pairB):
        # do the two pairs define the same line? check pairA endpoints collinear with pairB line
        a1,a2=pairA;b1,b2=pairB
        return coll3v(seeds[b1],seeds[b2],seeds[a1])<1e-7 and coll3v(seeds[b1],seeds[b2],seeds[a2])<1e-7
    hits=[]
    for k in keys:
        ap,op=k
        for s1,s2 in combinations(names,2):
            devs=[]
            for qi in range(len(quadlist)):
                seeds=quadlist[qi]
                P=d1_all[qi][k]
                devs.append(coll3v(seeds[s1],seeds[s2],P))
            if max(devs)<1e-9:
                # triviality: target line coincides with a construction line
                seeds0=quadlist[0]
                if same_line(seeds0,(s1,s2),ap) or same_line(seeds0,(s1,s2),op): continue
                # also trivial if the intersection point IS a seed trivially — skip for now
                hits.append((k,s1,s2,max(devs)))
    print('non-trivial depth1-on-line hits:',len(hits))
    seen=set()
    for h in hits[:30]:
        key=(h[1],h[2],h[0][0],h[0][1])
        print('  X(',h[0][0],'x',h[0][1],') on line',h[1],h[2],f'{h[3]:.0e}')

scan()
