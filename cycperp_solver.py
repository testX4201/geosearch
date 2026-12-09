"""Eliminated solver for cyclic polygons with an auxiliary point M satisfying
perpendicularity constraints. The first two constraints determine M linearly;
remaining constraints become nonlinear consistency equations in polygon shape."""
import numpy as np,torch
from scipy.optimize import least_squares
from gpu_miner import VALL
from miner3 import convex_hull_order,degenerate

def cyclic_torch(z,n):
    gaps=torch.softmax(torch.cat([z.new_zeros(1),z[:n-1]]),dim=0)*(2*np.pi)
    th=torch.cat([z.new_zeros(1),torch.cumsum(gaps,dim=0)[:-1]])
    return torch.stack([torch.cos(th),torch.sin(th)],dim=1)

def split_conds(conds):
    ps=[c for c in conds if c[0]=='pperp'];ms=[c for c in conds if c[0]!='pperp']
    return ps,ms

def make_elim_resid(conds,n):
    ps,ms=split_conds(conds)
    def resid(z):
        P=cyclic_torch(z,n);V=VALL[:n]
        ds=[];bs=[]
        for c in ps:
            ii=V.index(c[1]);a=P[V.index(c[2][0])];b=P[V.index(c[2][1])]
            d=b-a;ds.append(d);bs.append((P[ii]*d).sum())
        if len(ps)>=2:
            A=torch.stack(ds[:2]);bb=torch.stack(bs[:2])
            M=torch.linalg.solve(A,bb)
        else:M=torch.zeros(2,dtype=z.dtype,device=z.device)
        rs=[]
        for d,b in zip(ds[2:],bs[2:]):rs.append((M*d).sum()-b)
        def ln(ss):
            v=P[V.index(ss[0])]-P[V.index(ss[1])];return torch.sqrt((v*v).sum()+1e-30)
        def acosang(t):
            bb=P[V.index(t[1])];v1=P[V.index(t[0])]-bb;v2=P[V.index(t[2])]-bb
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        for c in ms:
            if c[0]=='eq':rs.append((ln(c[1]))**2-(ln(c[2]))**2)
            elif c[0]=='perp':rs.append(((P[V.index(c[1][0])]-P[V.index(c[1][1])])*(P[V.index(c[2][0])]-P[V.index(c[2][1])])).sum())
            elif c[0]=='ang':rs.append(acosang(c[1])-acosang(c[2]))
            elif c[0]=='prod':rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
            elif c[0]=='prod3':rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
            elif c[0]=='ptol':rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
            elif c[0]=='sum':rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
            elif c[0]=='area':
                def ar(t):
                    a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
        return torch.stack(rs)
    return resid

def lm_elim(conds,n,z0,iters=24):
    batch,nvar=z0.shape;fres=make_elim_resid(conds,n)
    z=z0.detach().clone();lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None]
    one=torch.func.jacrev(fres)
    for _ in range(iters):
        R=torch.vmap(fres)(z);loss=(R*R).sum(1)
        J=torch.vmap(one)(z)
        JTJ=torch.einsum('bki,bkj->bij',J,J)+lam[:,None,None]*eye
        rhs=torch.einsum('bki,bk->bi',J,R)
        try:de=torch.linalg.solve(JTJ,rhs)
        except Exception:de=torch.linalg.lstsq(JTJ,rhs[:,:,None]).solution[:,:,0]
        zn=z-de;Rn=torch.vmap(fres)(zn);ln=(Rn*Rn).sum(1)
        acc=(ln<loss)&torch.isfinite(ln)
        z=torch.where(acc[:,None],zn,z);lam=torch.where(acc,lam*0.35,lam*12).clamp(1e-11,1e8)
    R=torch.vmap(fres)(z)
    return z,torch.abs(R).max(1).values

def seeds_elim(batch,n,rng,device):
    return torch.tensor(rng.normal(0,.45,(batch,n-1)),dtype=torch.float64,device=device)

def cyclic_np(z,n):
    logits=np.r_[0.,z];w=np.exp(logits-logits.max());w=w/w.sum();gaps=w*2*np.pi
    th=np.r_[0.,np.cumsum(gaps)[:-1]]
    return np.c_[np.cos(th),np.sin(th)]

def elim_cpu_resid(z,conds,n):
    P=cyclic_np(z,n);V=VALL[:n];ps,ms=split_conds(conds)
    ds=[];bs=[]
    for c in ps:
        ii=V.index(c[1]);a=P[V.index(c[2][0])];b=P[V.index(c[2][1])]
        d=b-a;ds.append(d);bs.append(P[ii]@d)
    out=[]
    if len(ps)>=2:
        try:M=np.linalg.solve(np.array(ds[:2]),np.array(bs[:2]))
        except Exception:return np.ones(max(1,len(conds)))*100
        out += [float(M@d-b) for d,b in zip(ds[2:],bs[2:])]
    if ms:
        import gpu_miner
        out += list(gpu_miner.cpu_resid(P,ms))
    return np.array(out)

def recover_M(P,ps,n):
    V=VALL[:n];ds=[];bs=[]
    for c in ps:
        ii=V.index(c[1]);a=P[V.index(c[2][0])];b=P[V.index(c[2][1])]
        d=b-a;ds.append(d);bs.append(P[ii]@d)
    if len(ps)<2:return np.zeros(2)
    return np.linalg.solve(np.array(ds[:2]),np.array(bs[:2]))

def refine_elim(z0,conds,n):
    ps,ms=split_conds(conds)
    try:
        sol=least_squares(lambda z:elim_cpu_resid(z,conds,n),z0,method='trf',max_nfev=500,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        if np.abs(elim_cpu_resid(sol.x,conds,n)).max()<1e-10:
            P=cyclic_np(sol.x,n);return P,recover_M(P,ps,n)
    except Exception:pass
    return None

def solve_cycperp(conds,n,seed=0,batch=640,need=5):
    rng=np.random.RandomState(seed);dev='cuda' if torch.cuda.is_available() else 'cpu'
    z0=seeds_elim(batch,n,rng,dev);z,mx=lm_elim(conds,n,z0)
    zz=z.detach().cpu().numpy();good=np.where((mx<2e-7).detach().cpu().numpy())[0]
    out=[]
    for q in good:
        r=refine_elim(zz[q],conds,n)
        if r is None:continue
        P,M=r
        if not convex_hull_order(P,n) or degenerate(P,n):continue
        if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<.08:continue
        out.append((P,M))
        if len(out)>=need:break
    return out
