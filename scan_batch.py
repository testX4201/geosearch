import sys, numpy as np
from pent_solver import solve_poly, scan_objs

def run(n,conds,tag,trials,seed):
    rng=np.random.RandomState(seed)
    inst=[]
    for t in range(trials):
        P,res=solve_poly(n,conds,rng,tries=6)
        if P is not None: inst.append(P)
    print(tag,'solved:',len(inst),flush=True)
    if len(inst)<8: return
    worlds=[]
    for P in inst[:30]:
        out,Xs,lk=scan_objs(P,n,tag,{})
        worlds.append(set(out))
    common=set.intersection(*worlds) if worlds else set()
    print(tag,'common hits:',len(common),flush=True)
    for c in sorted(common)[:12]: print(' ',tag,c,flush=True)

if __name__=='__main__':
    fams=[
        (5,[('para','AB','CD'),('para','BC','DE'),('eq','AC','DE')],'p5-a',120,0),
        (5,[('perp','AC','BD'),('eq','AB','DE'),('para','BC','AE')],'p5-b',120,1),
        (6,[('para','AB','DE'),('para','BC','EF'),('eq','AC','DF')],'p6-a',80,2),
        (6,[('para','AB','DE'),('perp','AD','BE'),('eq','AC','DF')],'p6-b',80,3),
    ]
    for n,c,tg,tr,sd in fams:
        run(n,c,tg,tr,sd)
