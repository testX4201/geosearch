"""Hidden spiral-similarity template miner: backward-invention lane."""
import sys
import numpy as np
from itertools import combinations
import gpu_miner
from gpu_miner import canonical_angle, canonical_seg

BASE_RAND=gpu_miner.rand_gpu_conds

def sim_conditions(center,a,b,c,d):
    # Triangles center-a-b and center-c-d directly similar:
    # angle at center equal, and |center-a|/|center-c| = |center-b|/|center-d|.
    ca=canonical_seg(center,a);cb=canonical_seg(center,b);cc=canonical_seg(center,c);cd=canonical_seg(center,d)
    return [('ang',canonical_angle(a+center+b),canonical_angle(c+center+d)),
            ('prod',ca,cd,cb,cc)]

def rand_spiral(rng,n,k):
    V='ABCDEF'[:n]
    if n==5:
        center=V[rng.randint(n)]
        rest=[x for x in V if x!=center]
        perm=rng.permutation(rest)
        a,b,c,d=list(perm)
        conds=sim_conditions(center,a,b,c,d)
        # add simple couplings; avoid duplicating the pair-type segment constraints
        segs=[''.join(x) for x in combinations(V,2)]
        used={tuple(sorted([x[1],x[2]])) for x in conds if len(x)>=3}
        while len(conds)<k:
            t=['perp','para','eq'][rng.randint(3)]
            if t=='eq' and any(x[0]=='eq' for x in conds): continue
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2: continue
            if t!='eq' and set(s1)&set(s2): continue
            pair=tuple(sorted([s1,s2]))
            if pair in used: continue
            used.add(pair);conds.append((t,s1,s2))
        return conds if len(conds)==k else None
    # hexagon: two overlapping hidden spiral similarities centered at two hexagon vertices
    centers=list(rng.choice(np.array(list(V)),size=2,replace=False))
    endpoints=[x for x in V if x not in centers]
    conds=[]
    used_angles=set()
    for cen in centers:
        perm=rng.permutation(endpoints)
        a,b,c,d=list(perm)
        sc=sim_conditions(cen,a,b,c,d)
        if sc[0][1] in used_angles or sc[0][2] in used_angles: return None
        used_angles.add(sc[0][1]);used_angles.add(sc[0][2])
        conds.extend(sc)
    # optional fifth simple coupling for k=5
    if k>=5:
        segs=[''.join(x) for x in combinations(V,2)]
        while len(conds)<k:
            t=['perp','para','eq'][rng.randint(3)]
            if t=='eq' and any(x[0]=='eq' for x in conds): continue
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2 or (t!='eq' and set(s1)&set(s2)): continue
            conds.append((t,s1,s2))
    return conds[:k] if len(conds)>=k else None

gpu_miner.rand_gpu_conds=rand_spiral

if __name__=='__main__':
    gpu_miner.gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
