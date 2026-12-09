"""Deep tangency lane driver: tangential polygons with diagonals tangent to the incircle,
optionally coupled to a cyclic vertex quadruple. Reuses mixed_miner's solver/scanner."""
import sys
import numpy as np
import mixed_miner
import gpu_miner
from gpu_miner import VALL


def rand_deep_conds(rng,n,k):
    V=VALL[:n]
    diags=[]
    for i in range(n):
        for j in range(i+1,n):
            if (j-i)%n not in (1,n-1):diags.append(V[i]+V[j])
    for _ in range(400):
        mode='mixed' if rng.rand()<0.62 else 'pure'
        conds=[]
        if mode=='mixed':
            ids=sorted(rng.choice(len(V),size=4,replace=False).tolist())
            quad=''.join(V[int(i)] for i in ids)
            if mixed_miner.brianchon_opposite_quad(quad,n):continue
            conds=[('cyc4',quad),('tdiag',str(rng.choice(diags)))]
            need=k-2
        else:
            ds=list(rng.choice(diags,size=2,replace=False))
            conds=[('tdiag',str(ds[0])),('tdiag',str(ds[1]))]
            need=k-2
        if need<0:continue
        if need:
            extra=gpu_miner.rand_gpu_conds(rng,n,need)
            if extra is None:continue
            if any(c[0] in ('para','areasum','sum') for c in extra):continue
            if sum(c[0]=='eq' for c in extra)>1:continue
            conds += list(extra)
        usedv=set()
        for c in conds:
            for x in c[1:]:
                if isinstance(x,str):usedv.update(x)
        if len(usedv)<n:continue
        if gpu_miner.angle_fan_decoys(conds,n):continue
        return conds
    return None

mixed_miner.rand_mixed_conds=rand_deep_conds

if __name__=='__main__':
    mixed_miner.tangential_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]) if len(sys.argv)>6 else 768)
