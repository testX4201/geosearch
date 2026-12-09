import sys
from itertools import combinations
import mixed_miner
from gpu_miner import VALL

def exhaustive(n,wid,batch=1536):
    V=VALL[:n]
    quads=[''.join(q) for q in combinations(V,4) if not mixed_miner.brianchon_opposite_quad(''.join(q),n)]
    it=iter(quads)
    def gen(rng,n0,k):
        q=next(it)
        return [('cyc4',q)]
    mixed_miner.rand_mixed_conds=gen
    mixed_miner.tangential_worker(wid,n,len(quads),1,970000,batch)

if __name__=='__main__':
    exhaustive(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 1536)
