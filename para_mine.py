"""Targeted affine parallel-chain pentagon/hexagon miner."""
import sys
import numpy as np
from itertools import combinations
import gpu_miner

def rand_para(rng,n,k):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    conds=[];used=set();tries=0
    while len(conds)<k and tries<400:
        tries+=1
        s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
        if s1==s2 or set(s1)&set(s2): continue
        pair=tuple(sorted([s1,s2]))
        if pair in used: continue
        # no transitive triviality within inputs
        if any(c[1]==s1 and c[2]==s2 for c in conds): continue
        used.add(pair);conds.append(('para',s1,s2))
    if len(conds)==k:
        used_vertices=set()
        for c in conds: used_vertices.update(c[1]+c[2])
        if len(used_vertices)<n: return None
    return conds if len(conds)==k else None

gpu_miner.rand_gpu_conds=rand_para
if __name__=='__main__':
    gpu_miner.gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
