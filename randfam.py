"""Random condition-family miner for pentagons/hexagons. Each worker mines random condition triples."""
import sys, numpy as np
from itertools import combinations
from pent_solver import solve_poly
from constr_scan import scanworld

def rand_conds(rng,n,k=3):
    V='ABCDEF'[:n]
    segs=list(combinations(V,2))
    conds=[]
    used=set()
    types=['eq','para','perp']
    for _ in range(k):
        for try_ in range(30):
            t=types[rng.randint(3)]
            if t=='eq':
                s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
                if s1!=s2:
                    c=(t,''.join(s1),''.join(s2))
                    if c not in used: conds.append(c);used.add(c);break
            else:
                s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
                if s1!=s2 and not set(s1)&set(s2):
                    c=(t,''.join(s1),''.join(s2))
                    if c not in used: conds.append(c);used.add(c);break
    return conds

def worker(wid,n,nfams,seed):
    rng=np.random.RandomState(seed+wid*1000)
    for f in range(nfams):
        conds=rand_conds(rng,n,3)
        tag='w%d-f%d-%s'%(wid,f,n)
        inst=[]
        for t in range(60):
            P,res=solve_poly(n,conds,rng,tries=4)
            if P is not None: inst.append(P)
            if len(inst)>=8: break
        if len(inst)<8:
            print(tag,'conds',conds,'underdetermined (%d)'%len(inst),flush=True);continue
        worlds=[scanworld(P,n) for P in inst]
        common=set.intersection(*worlds)
        if common:
            print(tag,'CONDS',conds,'COMMON-HITS',len(common),flush=True)
            for c in sorted(common)[:8]: print('  HIT',tag,c,flush=True)
        else:
            print(tag,'conds',conds,'barren',flush=True)

if __name__=='__main__':
    worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
