"""Tangential polygons with an auxiliary point X defined as the intersection of two vertex connector lines.
X is determinate (not an extra variable); nonlinear vertex/X metric constraints are solved directly
in the tangent-gap coordinates of the polygon."""
import numpy as np,torch
from scipy.optimize import least_squares
from mixed_miner import tpoints_torch,seeds_tangent,tpoints_np
from gpu_miner import VALL,greedy_diverse
from miner3 import convex_hull_order,degenerate

def parse_lines(conds):
    return [c[1] for c in conds if c[0]=='pcon']

def line_intersect_torch(a,b,c,d):
    den=(b[0]-a[0])*(d[1]-c[1])-(b[1]-a[1])*(d[0]-c[0])
    tt=((c[0]-a[0])*(d[1]-c[1])-(c[1]-a[1])*(d[0]-c[0]))/(den+1e-30)
    return a+tt*(b-a)

def line_intersect_np(a,b,c,d):
    den=np.cross(b-a,d-c)
    if abs(den)<1e-13:return None
    tt=np.cross(c-a,d-c)/den
    return a+tt*(b-a)

def make_tpresid_torch(conds,n):
    V=VALL[:n];idx={v:i for i,v in enumerate(V)}
    lines=parse_lines(conds)
    l1,l2=(lines+[None,None])[:2]
    def resid(z):
        P=tpoints_torch(z,n)
        def vp(ch):return P[idx[ch]]
        if l1 is not None and l2 is not None:
            X=line_intersect_torch(vp(l1[0]),vp(l1[1]),vp(l2[0]),vp(l2[1]))
        else:X=P[0]*0
        def pt(ch):return X if ch=='X' else vp(ch)
        def sv(s):return pt(s[0])-pt(s[1])
        def ln(s):return torch.sqrt((sv(s)*sv(s)).sum()+1e-30)
        def acosang(t):
            b=pt(t[1]);v1=pt(t[0])-b;v2=pt(t[2])-b
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        rs=[]
        for c in conds:
            if c[0]=='pcon':continue
            if c[0]=='eq' or c[0]=='xeq':
                v1=sv(c[1]);v2=sv(c[2]);rs.append((v1*v1).sum()-(v2*v2).sum())
            elif c[0]=='para':rs.append(sv(c[1])[0]*sv(c[2])[1]-sv(c[1])[1]*sv(c[2])[0])
            elif c[0]=='perp':rs.append((sv(c[1])*sv(c[2])).sum())
            elif c[0]=='ang':rs.append(acosang(c[1])-acosang(c[2]))
            elif c[0] in ('prod','xprod'):
                rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
            elif c[0] in ('sum','xsum'):
                rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
            elif c[0]=='tdiag':
                aa,bb=pt(c[1][0]),pt(c[1][1]);vv=bb-aa
                cr=aa[0]*bb[1]-aa[1]*bb[0]
                rs.append(torch.abs(cr)/torch.sqrt((vv*vv).sum()+1e-30)-1.0)
            elif c[0] in ('prod3','xprod3'):
                rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
            elif c[0] in ('ptol','xptol'):
                rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
            elif c[0]=='cyc4':
                rows=[]
                for ch in c[1]:
                    xx,yy=pt(ch);rows.append(torch.stack([xx,yy,xx*xx+yy*yy,xx*0+1]))
                rs.append(torch.linalg.det(torch.stack(rows)))
            elif c[0]=='area':
                def ar(t):
                    aa,bb,dd=pt(t[0]),pt(t[1]),pt(t[2])
                    return ((bb[0]-aa[0])*(dd[1]-aa[1])-(bb[1]-aa[1])*(dd[0]-aa[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
            elif c[0]=='areasum':
                def ar(t):
                    aa,bb,dd=pt(t[0]),pt(t[1]),pt(t[2])
                    return ((bb[0]-aa[0])*(dd[1]-aa[1])-(bb[1]-aa[1])*(dd[0]-aa[0]))/2
                rs.append(ar(c[1])+ar(c[2])-ar(c[3])-ar(c[4]))
        if not rs:return torch.zeros(1,dtype=z.dtype,device=z.device)
        return torch.stack(rs)
    return resid

def lm_tpsolve(conds,n,z0,iters=24):
    batch,nvar=z0.shape
    fres=make_tpresid_torch(conds,n)
    z=z0.detach().clone();lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None]
    jacsingle=torch.func.jacrev(fres)
    for _ in range(iters):
        R=torch.vmap(fres)(z);loss=(R*R).sum(1)
        J=torch.vmap(jacsingle)(z)
        JTJ=torch.einsum('bki,bkj->bij',J,J)+lam[:,None,None]*eye
        rhs=torch.einsum('bki,bk->bi',J,R)
        try:delta=torch.linalg.solve(JTJ,rhs)
        except Exception:delta=torch.linalg.lstsq(JTJ,rhs[:,:,None]).solution[:,:,0]
        zn=z-delta;Rn=torch.vmap(fres)(zn);ln=(Rn*Rn).sum(1)
        acc=(ln<loss)&torch.isfinite(ln)
        z=torch.where(acc[:,None],zn,z);lam=torch.where(acc,lam*0.35,lam*12).clamp(1e-11,1e8)
    R=torch.vmap(fres)(z)
    return z,torch.abs(R).max(1).values

def tpresid_z(z,conds,n):
    V=VALL[:n];idx={v:i for i,v in enumerate(V)}
    P=tpoints_np(z,n)
    if P is None:return np.ones(max(1,len([c for c in conds if c[0]!='pcon'])))*100
    lines=parse_lines(conds);l1,l2=(lines+[None,None])[:2]
    if l1 is not None and l2 is not None:
        X=line_intersect_np(P[idx[l1[0]]],P[idx[l1[1]]],P[idx[l2[0]]],P[idx[l2[1]]])
        if X is None:return np.ones(max(1,len([c for c in conds if c[0]!='pcon'])))*100
    else:X=np.zeros(2)
    def pt(ch):return X if ch=='X' else P[idx[ch]]
    def ln(s):return float(np.linalg.norm(pt(s[0])-pt(s[1])))
    def ang(t):
        b=pt(t[1]);v1=pt(t[0])-b;v2=pt(t[2])-b
        return float(v1@v2/np.sqrt((v1@v1)*(v2@v2)+1e-30))
    rs=[]
    for c in conds:
        if c[0]=='pcon':continue
        if c[0] in ('eq','xeq'):rs.append(ln(c[1])**2-ln(c[2])**2)
        elif c[0]=='para':
            u=pt(c[1][0])-pt(c[1][1]);v=pt(c[2][0])-pt(c[2][1]);rs.append(float(np.cross(u,v)))
        elif c[0]=='perp':
            u=pt(c[1][0])-pt(c[1][1]);v=pt(c[2][0])-pt(c[2][1]);rs.append(float(u@v))
        elif c[0]=='ang':rs.append(ang(c[1])-ang(c[2]))
        elif c[0] in ('prod','xprod'):rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
        elif c[0] in ('sum','xsum'):rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
        elif c[0]=='tdiag':
            aa,bb=pt(c[1][0]),pt(c[1][1]);vv=bb-aa
            rs.append(abs(float(np.cross(aa,bb)))/max(1e-30,float(np.sqrt(vv@vv)))-1.0)
        elif c[0] in ('prod3','xprod3'):rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
        elif c[0] in ('ptol','xptol'):rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
        elif c[0]=='cyc4':
            rows=[]
            for ch in c[1]:
                xx,yy=pt(ch);rows.append([xx,yy,xx*xx+yy*yy,1.0])
            rs.append(float(np.linalg.det(np.array(rows))))
        elif c[0]=='area':
            def ar(t):
                aa,bb,dd=pt(t[0]),pt(t[1]),pt(t[2])
                return float(np.cross(bb-aa,dd-aa)/2)
            rs.append(ar(c[1])**2-ar(c[2])**2)
        elif c[0]=='areasum':
            def ar(t):
                aa,bb,dd=pt(t[0]),pt(t[1]),pt(t[2])
                return float(np.cross(bb-aa,dd-aa)/2)
            rs.append(ar(c[1])+ar(c[2])-ar(c[3])-ar(c[4]))
    return np.array(rs if rs else [0.0])

def refine_tangpoint(z0,conds,n):
    try:
        sol=least_squares(lambda z:tpresid_z(z,conds,n),z0,method='trf',max_nfev=500,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        P=tpoints_np(sol.x,n)
        if P is not None and np.abs(tpresid_z(sol.x,conds,n)).max()<1e-10:return P
    except Exception:pass
    return None

def solve_tangpoint(conds,n,seed=0,batch=640,need=5):
    rng=np.random.RandomState(seed)
    dev='cuda' if torch.cuda.is_available() else 'cpu'
    z0=seeds_tangent(batch,n,rng,dev)
    z,mx=lm_tpsolve(conds,n,z0)
    zz=z.detach().cpu().numpy();good=np.where((mx<2e-7).detach().cpu().numpy())[0]
    zcand=greedy_diverse([zz[q] for q in good],min(len(good),need*4))
    raw=[]
    for zq in zcand:
        P=refine_tangpoint(zq,conds,n)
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

def xpoint_np(P,conds,n):
    V=VALL[:n];idx={v:i for i,v in enumerate(V)};lines=parse_lines(conds)
    if len(lines)!=2:return None
    l1,l2=lines
    return line_intersect_np(P[idx[l1[0]]],P[idx[l1[1]]],P[idx[l2[0]]],P[idx[l2[1]]])
