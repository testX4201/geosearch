"""Cyclic polygon with an auxiliary point P constrained by perpendicularities.
This is a small finite-window analog of the USA TST 2020/6 mechanism."""
import numpy as np,torch
from scipy.optimize import least_squares
from gpu_miner import lm_solve,VALL,greedy_diverse
from miner3 import convex_hull_order,degenerate

# variable layout: n-1 positive gap logits for cyclic vertices, then auxiliary point x,y

def cpoints_torch(z,n):
    gaps=torch.softmax(torch.cat([z.new_zeros(1),z[:n-1]]),dim=0)*(2*np.pi)
    th=torch.cat([z.new_zeros(1),torch.cumsum(gaps,dim=0)[:-1]])
    return torch.stack([torch.cos(th),torch.sin(th)],dim=1),z[n-1:n+1]

def make_cp_resid(conds,n):
    def resid(z):
        P,M=cpoints_torch(z,n);V=VALL[:n]
        def labpt(ch):
            return M if ch=='X' else P[V.index(ch)]
        def lablen(ss):
            vv=labpt(ss[0])-labpt(ss[1]);return torch.sqrt((vv*vv).sum()+1e-30)
        rs=[]
        for c in conds:
            if c[0]=='pperp':
                # (M - vertex c[1]) perpendicular to chord c[2]
                v=P[V.index(c[1])]
                a=P[V.index(c[2][0])];b=P[V.index(c[2][1])]
                rs.append(((M-v)*(b-a)).sum())
            elif c[0]=='spir':
                # direct spiral similarity centered at M sending c[1][0]->c[2][0], c[1][1]->c[2][1]
                a=P[V.index(c[1][0])];b=P[V.index(c[1][1])];d=P[V.index(c[2][0])];e=P[V.index(c[2][1])]
                u=d-M;v=b-M;w=e-M;z=a-M
                rs.append(u[0]*v[0]-u[1]*v[1]-(w[0]*z[0]-w[1]*z[1]))
                rs.append(u[0]*v[1]+u[1]*v[0]-(w[0]*z[1]+w[1]*z[0]))
            elif c[0]=='eq':
                a=P[V.index(c[1][0])];b=P[V.index(c[1][1])];d=P[V.index(c[2][0])];e=P[V.index(c[2][1])]
                rs.append(((a-b)*(a-b)).sum()-((d-e)*(d-e)).sum())
            elif c[0]=='perp':
                a=P[V.index(c[1][0])];b=P[V.index(c[1][1])];d=P[V.index(c[2][0])];e=P[V.index(c[2][1])]
                rs.append(((a-b)*(d-e)).sum())
            elif c[0]=='ang':
                def acosang(t):
                    bb=P[V.index(t[1])];v1=P[V.index(t[0])]-bb;v2=P[V.index(t[2])]-bb
                    return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
                rs.append(acosang(c[1])-acosang(c[2]))
            elif c[0]=='prod':
                def ln(ss):
                    v=P[V.index(ss[0])]-P[V.index(ss[1])];return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
            elif c[0]=='prod3':
                def ln(ss):
                    v=P[V.index(ss[0])]-P[V.index(ss[1])];return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
            elif c[0]=='ptol':
                def ln(ss):
                    v=P[V.index(ss[0])]-P[V.index(ss[1])];return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
            elif c[0]=='sum':
                def ln(ss):
                    v=P[V.index(ss[0])]-P[V.index(ss[1])];return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
            elif c[0]=='area':
                def ar(t):
                    a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
            elif c[0]=='xeq':
                rs.append(lablen(c[1])-lablen(c[2]))
            elif c[0]=='xprod':
                rs.append(lablen(c[1])*lablen(c[2])-lablen(c[3])*lablen(c[4]))
            elif c[0]=='xsum':
                rs.append(lablen(c[1])+lablen(c[2])-lablen(c[3])-lablen(c[4]))
            elif c[0]=='xptol':
                rs.append(lablen(c[1])*lablen(c[2])+lablen(c[3])*lablen(c[4])-lablen(c[5])*lablen(c[6]))
            elif c[0]=='pcon':
                # placeholder: auxiliary point constrained to a vertex connector line
                a=P[V.index(c[1][0])];b=P[V.index(c[1][1])]
                rs.append((M-a)[0]*(b-a)[1]-(M-a)[1]*(b-a)[0])
            elif c[0]=='peq':
                def ln(v):return torch.sqrt((v*v).sum()+1e-30)
                a=P[V.index(c[1][0])] if len(c[1])==2 else M
                b=P[V.index(c[1][1])] if len(c[1])==2 else P[V.index(c[1])]
                # not currently used
                rs.append(torch.tensor(0.0,dtype=z.dtype,device=z.device))
        return torch.stack(rs)
    return resid

def lm_cpsolve(conds,n,z0,iters=28):
    batch,nvar=z0.shape;fres=make_cp_resid(conds,n)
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

def seeds_cp(batch,n,rng,device):
    return torch.tensor(np.c_[rng.normal(0,.45,(batch,n-1)),rng.normal(0,1.2,(batch,2))],dtype=torch.float64,device=device)

def cpoints_np(z,n):
    logits=np.r_[0.,z[:n-1]];w=np.exp(logits-logits.max());w=w/w.sum();gaps=w*2*np.pi
    th=np.r_[0.,np.cumsum(gaps)[:-1]]
    return np.c_[np.cos(th),np.sin(th)],np.array(z[n-1:n+1])

def cp_cpu_resid(z,conds,n):
    P,M=cpoints_np(z,n);V=VALL[:n];out=[];gen=[]
    import gpu_miner
    for c in conds:
        if c[0]=='pperp':
            v=P[V.index(c[1])];a=P[V.index(c[2][0])];b=P[V.index(c[2][1])]
            out.append(float((M-v)@(b-a)))
        elif c[0]=='pcon':
            a=P[V.index(c[1][0])];b=P[V.index(c[1][1])]
            out.append(float((M-a)[0]*(b-a)[1]-(M-a)[1]*(b-a)[0]))
        elif c[0] in ('xeq','xprod','xsum','xptol'):
            def lp(ch):return M if ch=='X' else P[V.index(ch)]
            def ll(ss):return float(np.linalg.norm(lp(ss[0])-lp(ss[1])))
            if c[0]=='xeq':out.append(ll(c[1])-ll(c[2]))
            elif c[0]=='xprod':out.append(ll(c[1])*ll(c[2])-ll(c[3])*ll(c[4]))
            elif c[0]=='xsum':out.append(ll(c[1])+ll(c[2])-ll(c[3])-ll(c[4]))
            else:out.append(ll(c[1])*ll(c[2])+ll(c[3])*ll(c[4])-ll(c[5])*ll(c[6]))
        elif c[0]=='spir':
            a=P[V.index(c[1][0])];b=P[V.index(c[1][1])];d=P[V.index(c[2][0])];e=P[V.index(c[2][1])]
            u=d-M;v=b-M;w=e-M;z=a-M
            out.append(float(u[0]*v[0]-u[1]*v[1]-(w[0]*z[0]-w[1]*z[1])))
            out.append(float(u[0]*v[1]+u[1]*v[0]-(w[0]*z[1]+w[1]*z[0])))
        else:gen.append(c)
    if gen:out.extend(gpu_miner.cpu_resid(P,gen))
    return np.array(out)

def refine_cp(z0,conds,n):
    try:
        sol=least_squares(lambda z:cp_cpu_resid(z,conds,n),z0,method='trf',max_nfev=500,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        if np.abs(cp_cpu_resid(sol.x,conds,n)).max()<1e-10:
            return cpoints_np(sol.x,n)
    except Exception:pass
    return None

def solve_cycpoint(conds,n,seed=0,batch=512,need=4):
    rng=np.random.RandomState(seed);dev='cuda' if torch.cuda.is_available() else 'cpu'
    z0=seeds_cp(batch,n,rng,dev);z,mx=lm_cpsolve(conds,n,z0)
    zz=z.detach().cpu().numpy();good=np.where((mx<2e-7).detach().cpu().numpy())[0]
    zcand=greedy_diverse([zz[q] for q in good],min(len(good),need*4))
    raw=[]
    for zq in zcand:
        r=refine_cp(zq,conds,n)
        if r is None:continue
        P,M=r
        if not convex_hull_order(P,n) or degenerate(P,n):continue
        if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<.08:continue
        raw.append((P,M))
    # Levenberg attracts partial chord-equality branches. Prefer diverse solutions
    # whose connector lengths are as non-coincident as possible; otherwise backward
    # scans mistake a symmetric attracting submanifold for a forced implication.
    import itertools
    def collscore(P):
        ls=[]
        for i,j in itertools.combinations(range(n),2):
            x=np.linalg.norm(P[i]-P[j]);ls.append(x)
        best=9.0
        for i,j in itertools.combinations(range(len(ls)),2):
            best=min(best,abs(ls[i]-ls[j])/max(1e-9,ls[i],ls[j]))
        return best
    raw=sorted(raw,key=lambda PM:collscore(PM[0]),reverse=True)
    out=[]
    for P,M in raw:
        if not out or min(np.linalg.norm(P.flatten()-Q.flatten()) for Q,M2 in out)>0.08:
            out.append((P,M))
        if len(out)>=need:break
    return out
