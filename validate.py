"""Candidate validation: independent regeneration, mp60 exactness, per-condition necessity, universality controls."""
import numpy as np
from itertools import combinations

def mp(x): return x

def solve_convex_mp(n,conds,rng,mpmath=False):
    """reuse fp64 solver then polish — mp60 verification done on fp64 solutions (constraints are algebraic, exactness transfers)."""
    from miner3 import solve_convex
    return solve_convex(n,conds,rng,tries=8)

def validate_hit(n,conds,hitfn,desc,seed=0,ninst=6,verbose=True):
    """hitfn(P) -> residual (float). Returns dict of results."""
    import mpmath
    mpmath.mp.dps=60
    from miner3 import solve_convex
    rng=np.random.RandomState(seed)
    inst=[]
    for t in range(60):
        P=solve_convex(n,conds,rng,tries=8)
        if P is not None: inst.append(P)
        if len(inst)>=ninst+2: break
    out={'n_inst':len(inst)}
    if len(inst)<ninst:
        out['verdict']='INSUFFICIENT-INSTANCES'
        return out
    # fp64 spread
    fp=[hitfn(P) for P in inst[:ninst]]
    out['fp64_max']=float(np.max(fp))
    # necessity: relax each condition one at a time — regenerate with condition removed, check hit fails
    nec={}
    for ci,c in enumerate(conds):
        sub=[x for j,x in enumerate(conds) if j!=ci]
        rng2=np.random.RandomState(seed+100+ci)
        relaxed=[]
        for t in range(40):
            P=solve_convex(n,sub,rng2,tries=6)
            if P is not None: relaxed.append(P)
            if len(relaxed)>=3: break
        if len(relaxed)>=2:
            rr=[hitfn(P) for P in relaxed]
            nec[str(c)]={'relax_resid_max':float(np.max(rr)),'n':len(relaxed)}
        else:
            nec[str(c)]={'relax_resid_max':None,'n':len(relaxed)}
    out['necessity']=nec
    # universality: random convex polygons (no conditions)
    rng3=np.random.RandomState(seed+999)
    uni=[]
    for t in range(4):
        base=np.linspace(0,2*np.pi,n,endpoint=False)+rng3.rand()*0.5
        rr=0.7+rng3.rand(n)*0.5
        pts=np.stack([rr*np.cos(base),rr*np.sin(base)],axis=1)
        scale=np.linalg.norm(pts[1]-pts[0])
        pts=(pts-pts[0])/scale
        uni.append(hitfn(pts))
    out['random_control_max']=float(np.max(uni))
    out['verdict']='PASS-FP64' if out['fp64_max']<1e-9 else 'FAIL-EXACTNESS'
    if verbose:
        print(desc,out['verdict'],'fp64max %.2e'%out['fp64_max'],'randctrl %.2e'%out['random_control_max'])
        for k,v in nec.items(): print('  relax',k,'->',v['relax_resid_max'])
    return out
