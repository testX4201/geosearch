"""Validation helper for gpu_miner vertex-angle hits: exactness, necessity, controls."""
import sys, numpy as np
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import torch
from gpu_miner import lm_solve,seeds_torch,refine_cpu,greedy_diverse,unpack,angle_cos,cpu_resid
from miner3 import convex_hull_order,degenerate

def solve_family(conds,n=5,seed=0,batch=768,need=8):
    rng=np.random.RandomState(seed)
    z0=seeds_torch(batch,n,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=lm_solve(conds,n,z0)
    zz=z.detach().cpu().numpy();good=(mx<2e-7).detach().cpu().numpy()
    raw=[]
    for q in np.where(good)[0]:
        P0=unpack(zz[q],n)
        if not convex_hull_order(P0,n) or degenerate(P0,n): continue
        if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08: continue
        raw.append(P0)
    out=[]
    for P0 in greedy_diverse(raw,need+5):
        P=refine_cpu(P0,conds,n)
        if P is None or not convex_hull_order(P,n) or degenerate(P,n): continue
        if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<0.08: continue
        out.append(P)
    return greedy_diverse(out,need)

def vang_resid(P,t1,t2): return abs(angle_cos(P,t1)-angle_cos(P,t2))

def validate_vang(conds,t1,t2,n=5,seed=0):
    inst=solve_family(conds,n,seed)
    print('full instances',len(inst))
    if inst:
        print('full max',max(vang_resid(P,t1,t2) for P in inst),'all',[float(vang_resid(P,t1,t2)) for P in inst[:8]])
    for i,c in enumerate(conds):
        sub=[x for j,x in enumerate(conds) if j!=i]
        rr=[]
        for s in range(seed+101+13*i,seed+105+13*i):
            z=solve_family(sub,n,s,batch=512,need=3)
            rr += [vang_resid(P,t1,t2) for P in z[:2]]
            if len(rr)>=4: break
        print('relax',c,'n',len(rr),'max',max(rr) if rr else None,'vals',[float(x) for x in rr[:4]])
if __name__=='__main__':
    pass

def vprod_resid(P,p1,p2):
    V='ABCDEF'[:P.shape[0]]
    def L(s): return np.linalg.norm(P[V.index(s[0])]-P[V.index(s[1])])
    return abs(L(p1[0])*L(p1[1])-L(p2[0])*L(p2[1]))

def validate_prod(conds,p1,p2,n=5,seed=0):
    inst=solve_family(conds,n,seed)
    print('full instances',len(inst))
    if inst:
        print('full max',max(vprod_resid(P,p1,p2) for P in inst),'all',[float(vprod_resid(P,p1,p2)) for P in inst[:8]])
    for i,c in enumerate(conds):
        sub=[x for j,x in enumerate(conds) if j!=i]
        rr=[]
        for s in range(seed+101+13*i,seed+105+13*i):
            z=solve_family(sub,n,s,batch=512,need=3)
            rr += [vprod_resid(P,p1,p2) for P in z[:2]]
            if len(rr)>=4: break
        print('relax',c,'n',len(rr),'max',max(rr) if rr else None,'vals',[float(x) for x in rr[:4]])
