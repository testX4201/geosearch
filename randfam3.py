import sys, numpy as np
from itertools import combinations
from pent_solver import solve_poly
from constr_scan3 import scanworld3

def rand_conds(rng,n,k=4):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    conds=[];used=set()
    types=['eq','para','perp']
    tries=0
    while len(conds)<k and tries<120:
        tries+=1
        t=types[rng.randint(3)]
        s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
        if t=='eq':
            if s1==s2: continue
        else:
            if s1==s2 or set(s1)&set(s2): continue
        key=(t,)+tuple(sorted([s1,s2]))
        if key in used: continue
        used.add(key)
        conds.append((key[0],key[1],key[2]))
    return conds if len(conds)==k else None

def worker(wid,n,nfams,seed):
    rng=np.random.RandomState(seed+wid*733)
    for f in range(nfams):
        conds=rand_conds(rng,n,4)
        if conds is None: continue
        tag='w%d-f%d-n%d'%(wid,f,n)
        inst=[]
        for t in range(100):
            P,res=solve_poly(n,conds,rng,tries=5)
            if P is not None: inst.append(P)
            if len(inst)>=8: break
        if len(inst)<8:
            print(tag,'underdet',len(inst),flush=True);continue
        worlds=[scanworld3(P,n) for P in inst]
        common=set.intersection(*worlds)
        if common:
            print(tag,'CONDS',conds,'HITS',len(common),flush=True)
            for c in sorted(common)[:10]: print('  HIT',tag,c,flush=True)
        else:
            print(tag,'barren',flush=True)

if __name__=='__main__':
    worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
