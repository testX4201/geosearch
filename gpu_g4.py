# 2024G4 machine: trapezoid + length-transfer circle points
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def solve_trapezoid(ts,niter=80):
    # enforce AB parallel CD: direction of AB equals direction of CD
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        v=cr(B-A,D-C)/(torch.norm(B-A,dim=-1)*torch.norm(D-C,dim=-1)+1e-300)
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2)
            A2,B2,C2,D2=p2[:,0],p2[:,1],p2[:,2],p2[:,3]
            v2=cr(B2-A2,D2-C2)/(torch.norm(B2-A2,dim=-1)*torch.norm(D2-C2,dim=-1)+1e-300)
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-22)&(v.abs()>=1e-12)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
        for k,i in enumerate([1,2,3]):
            ts[:,i]=ts[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
    pts=mkquad_t(ts)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    final=(cr(B-A,D-C)/(torch.norm(B-A,dim=-1)*torch.norm(D-C,dim=-1)+1e-300)).abs()
    return ts,final<1e-10

def second_circ_isect_t(P1,P2,P3,known,center_guess):
    # intersect circle(center,radius) — simpler: circle centered at P with radius
    pass

def g4machine(pts):
    # trapezoid AB||CD; P=AD∩BC; X on circle ABC with PX=PC (X≠C); Y on circle ABD with PY=PD
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    P=lineX_t(A,D,B,C)  # note: for trapezoid, AD and BC are the legs — intersection P
    d['Pg4']=P
    # X: circle centered P radius |PC| intersect circumcircle ABC — pick not C
    cABC=circum_t(A,B,C)
    rABC=torch.norm(A-cABC,dim=-1)
    rPC=torch.norm(P-C,dim=-1)
    # circle-circle intersection
    def cc_isect(c1,r1,c2,r2,known):
        dd=c2-c1
        dist=torch.norm(dd,dim=-1,keepdim=True)
        aa=(r1*r1-r2*r2+dist*dist)/(2*dist+1e-300)
        hh=torch.sqrt(torch.clamp(r1*r1-aa*aa,min=0.0))
        xm=c1+aa*dd/(dist+1e-300)
        perp=torch.stack([-dd[...,1],dd[...,0]],dim=-1)/(dist+1e-300)
        cand1=xm+hh*perp
        cand2=xm-hh*perp
        pick=(torch.norm(cand1-known,dim=-1)>torch.norm(cand2-known,dim=-1))
        return torch.where(pick.unsqueeze(-1),cand1,cand2)
    X=cc_isect(cABC,rABC.unsqueeze(-1),P,rPC.unsqueeze(-1),C)
    cABD=circum_t(A,B,D)
    rABD=torch.norm(A-cABD,dim=-1)
    rPD=torch.norm(P-D,dim=-1)
    Y=cc_isect(cABD,rABD.unsqueeze(-1),P,rPD.unsqueeze(-1),D)
    d['Xg4']=X;d['Yg4']=Y
    Q=lineX_t(A,X,B,Y)
    d['Qg4']=Q
    # conclusion: PQ parallel AB
    d['g4dev']=(cr(Q-P,B-A)/(torch.norm(Q-P,dim=-1)*torch.norm(B-A,dim=-1)+1e-300)).abs()
    return d

if __name__=='__main__':
    print('dev',dev,flush=True)
    g=torch.Generator(device='cpu').manual_seed(33)
    init=torch.rand(1024,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(1024,1),init],dim=1).to(dev)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[gaps>0.25]
    ts,conv=solve_trapezoid(ts)
    ts=torch.remainder(ts,2*np.pi);ts,_=torch.sort(ts,dim=1)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[conv&(gaps>0.15)]
    print('trapezoid solutions',len(ts))
    pts=mkquad_t(ts)
    d=g4machine(pts)
    vv=torch.nan_to_num(d['g4dev'],nan=9.0)
    print('2024G4 validation: med %.2e frac %.3f'%(vv.median().item(),(vv<1e-8).float().mean().item()))
