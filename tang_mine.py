import sys, numpy as np
from itertools import combinations
from tang_solver import solve_tang
from constr_scan2 import scanworld

def rand_conds(rng,n,k):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    conds=[];used=set()
    types=['eq','para','perp']
    tries=0
    while len(conds)<k and tries<100:
        tries+=1
        t=types[rng.randint(3)]
        s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
        if t=='eq':
            if s1==s2: continue
        else:
            if s1==s2 or set(s1)&set(s2): continue
        key=(t,)+tuple(sorted([s1,s2]))
        if key in used: continue
        used.add(key);conds.append((key[0],key[1],key[2]))
    return conds if len(conds)==k else None

def worker(wid,n,nfams,k,seed):
    rng=np.random.RandomState(seed+wid*911)
    for f in range(nfams):
        conds=rand_conds(rng,n,k)
        if conds is None: continue
        tag='tw%d-f%d-n%d'%(wid,f,n)
        inst=[]
        for t in range(60):
            P=solve_tang(n,conds,rng,tries=6)
            if P is not None: inst.append(P)
            if len(inst)>=7: break
        if len(inst)<7:
            print(tag,'underdet',len(inst),flush=True);continue
        worlds=[scanworld(P,n) for P in inst]
        common=set.intersection(*worlds)
        if common:
            print(tag,'TANG-CONDS',conds,'HITS',len(common),flush=True)
            for c in sorted(common)[:10]: print('  THIT',tag,c,flush=True)
        else:
            print(tag,'barren',flush=True)

if __name__=='__main__':
    worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
