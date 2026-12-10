"""Lane-aware exactness/necessity validation for polygon-miner hits."""
import sys, numpy as np, torch
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
from gpu_miner import lm_solve,seeds_torch,refine_cpu,greedy_diverse,unpack
from miner3 import convex_hull_order,degenerate
from poly_triager import target_res

def solve_generic(conds,n,seed=0,batch=640,need=5):
    rng=np.random.RandomState(seed)
    z0=seeds_torch(batch,n,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=lm_solve(conds,n,z0)
    zz=z.detach().cpu().numpy();raw=[]
    for q in np.where((mx<2e-7).detach().cpu().numpy())[0]:
        P0=unpack(zz[q],n)
        if not convex_hull_order(P0,n) or degenerate(P0,n):continue
        if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08:continue
        raw.append(P0)
    out=[]
    for P0 in greedy_diverse(raw,need+5):
        P=refine_cpu(P0,conds,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):out.append(P)
    return greedy_diverse(out,need)

def solve_tangent(conds,n,seed=0,batch=640,need=5):
    from tangent_miner import seeds_tangent,lm_tsolve,tpoints_np,refine_tangent
    rng=np.random.RandomState(seed)
    z0=seeds_tangent(batch,n,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=lm_tsolve(conds,n,z0)
    zz=z.detach().cpu().numpy();out=[]
    for q in np.where((mx<2e-7).detach().cpu().numpy())[0]:
        P=refine_tangent(zz[q],conds,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):
            if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))>0.08:out.append(P)
    return greedy_diverse(out,need)

def solve_inner(conds,seed=0,batch=640,need=5):
    from inner_miner import seeds_inner,inside_convex
    n=6;rng=np.random.RandomState(seed)
    z0=seeds_inner(batch,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=lm_solve(conds,n,z0)
    zz=z.detach().cpu().numpy();raw=[]
    for q in np.where((mx<2e-7).detach().cpu().numpy())[0]:
        P0=unpack(zz[q],n)
        if not convex_hull_order(P0[:5],5) or degenerate(P0[:5],5):continue
        if not inside_convex(P0[:5],P0[5]):continue
        if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.06:continue
        raw.append(P0)
    out=[]
    for P0 in greedy_diverse(raw,need+5):
        P=refine_cpu(P0,conds,n)
        if P is not None and convex_hull_order(P[:5],5) and not degenerate(P[:5],5) and inside_convex(P[:5],P[5]):out.append(P)
    return greedy_diverse(out,need)

def solve_mixed(conds,n,seed=0,batch=640,need=5):
    from mixed_miner import seeds_tangent,lm_tsolve,tpoints_np,refine_tangent
    rng=np.random.RandomState(seed)
    z0=seeds_tangent(batch,n,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=lm_tsolve(conds,n,z0)
    zz=z.detach().cpu().numpy();good=np.where((mx<2e-7).detach().cpu().numpy())[0]
    from gpu_miner import greedy_diverse
    zcand=greedy_diverse([zz[q] for q in good],min(len(good),need*4))
    raw=[]
    for zq in zcand:
        P=refine_tangent(zq,conds,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):raw.append(P)
    import itertools
    def collscore(P):
        ls=[np.linalg.norm(P[i]-P[j]) for i,j in itertools.combinations(range(n),2)]
        return min(abs(ls[i]-ls[j])/max(1e-9,ls[i],ls[j]) for i,j in itertools.combinations(range(len(ls)),2))
    raw=sorted(raw,key=collscore,reverse=True)
    out=[]
    for P in raw:
        if not out or min(np.linalg.norm(P.flatten()-Q.flatten()) for Q in out)>0.08:out.append(P)
        if len(out)>=need:break
    return out

def solver_for(lane):
    if lane=='tg':return solve_tangent
    if lane=='mx':return solve_mixed
    if lane=='in':return solve_inner
    return solve_generic

def validate_hit(conds,n,h,lane='g',seed=99,batch=640):
    solve=solver_for(lane)
    if lane=='in':
        inst=solve(conds,seed=seed,batch=batch,need=5)
    else:inst=solve(conds,n,seed=seed,batch=batch,need=5)
    print('full inst',len(inst))
    if inst:print('full',[float(target_res(P,h)) for P in inst])
    for k,c in enumerate(conds):
        sub=[x for j,x in enumerate(conds) if j!=k];vals=[]
        for sd in range(seed+101+37*k,seed+105+37*k):
            try:
                z=solve(sub,seed=sd,batch=max(384,batch//2),need=2) if lane=='in' else solve(sub,n,seed=sd,batch=max(384,batch//2),need=2)
            except Exception:continue
            vals += [float(target_res(P,h)) for P in z[:2] if target_res(P,h)<100]
            if len(vals)>=4:break
        print('relax',c,vals)
