"""Free-polygon multi-circle lane: non-tangential pentagons/hexagons constrained by
one/two cyclic vertex quadruples plus nonlinear metric/angular couplings."""
import sys
import numpy as np
import gpu_miner
from gpu_miner import VALL
_orig_rand_gpu_conds=gpu_miner.rand_gpu_conds

def rand_circle_conds(rng,n,k):
    V=VALL[:n]
    for _ in range(500):
        conds=[]
        if n==6:
            for __ in range(100):
                q1=sorted(rng.choice(6,size=4,replace=False).tolist())
                q2=sorted(rng.choice(6,size=4,replace=False).tolist())
                if q1==q2:continue
                if len(set(q1)&set(q2))!=2:continue
                if len(set(q1)|set(q2))<6:continue
                break
            else:continue
            conds=[('cyc4',''.join(V[i] for i in q1)),('cyc4',''.join(V[i] for i in q2))]
            need=k-2
        else:
            ids=sorted(rng.choice(len(V),size=4,replace=False).tolist())
            conds=[('cyc4',''.join(V[i] for i in ids))]
            need=k-1
        if need<0:continue
        if need:
            extra=_orig_rand_gpu_conds(rng,n,need)
            if extra is None:continue
            if any(c[0] in ('para','areasum') for c in extra):continue
            if sum(c[0]=='eq' for c in extra)>1:continue
            conds+=list(extra)
        usedv=set()
        for c in conds:
            for x in c[1:]:
                if isinstance(x,str):usedv.update(x)
        if len(usedv)<n:continue
        if gpu_miner.angle_fan_decoys(conds,n):continue
        return conds
    return None

gpu_miner.rand_gpu_conds=rand_circle_conds

if __name__=='__main__':
    gpu_miner.gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]) if len(sys.argv)>6 else 768)
