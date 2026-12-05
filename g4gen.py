# 2024G4 encoding gen1
exec(open("gpu_gen1.py").read().split("if __name__")[0])
import torch,numpy as np

def solve_trap_gen(params,niter=90):
    # condition AB parallel CD; A=(0,0),B=(1,0) fixed so CD must be horizontal: dy=cy!
    params=params.clone()
    params[:,3]=params[:,1]  # enforce exactly: D.y = C.y gives AB||CD horizontal
    return params

def g4machine_gen(pts):
    d=gobjs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    # need AB<CD ordering and convex; P=AD∩BC
    P=lineX_t(A,D,B,C)
    d['Pg4']=P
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
    cABC=circum_t(A,B,C)
    rABC=torch.norm(A-cABC,dim=-1,keepdim=True)
    rPC=torch.norm(P-C,dim=-1,keepdim=True)
    X=cc_isect(cABC,rABC,P,rPC,C)
    cABD=circum_t(A,B,D)
    rABD=torch.norm(A-cABD,dim=-1,keepdim=True)
    rPD=torch.norm(P-D,dim=-1,keepdim=True)
    Y=cc_isect(cABD,rABD,P,rPD,D)
    d['Xg4']=X;d['Yg4']=Y
    Q=lineX_t(A,X,B,Y)
    d['Qg4']=Q
    d['g4dev']=(cr(Q-P,B-A)/(torch.norm(Q-P,dim=-1).clamp(min=1e-12)*torch.norm(B-A,dim=-1)+1e-300)).abs()
    return d

if __name__=='__main__':
    g=torch.Generator(device='cpu').manual_seed(51)
    cx=1.4+torch.rand(1500,generator=g)*1.2
    cy=0.5+torch.rand(1500,generator=g)*0.8
    dx=-0.4+torch.rand(1500,generator=g)*0.9
    dy=torch.zeros(1500)
    params=torch.stack([cx,cy,dx,dy],dim=1).to(dev)
    params=solve_trap_gen(params)
    pts=mkquad_gen_t(params)
    ok=convex_ok_t(pts)
    # also enforce CD>AB: |dx-cx|>1 hmm CD length = cx-dx (since same height) — trapezoid orientation: D left-ish, C right
    pts=pts[ok]
    print('convex trapezoids',len(pts))
    d=g4machine_gen(pts)
    vv=torch.nan_to_num(d['g4dev'],nan=9.0)
    finite=torch.isfinite(vv)&(vv<8)
    print('2024G4 general encoding: med %.2e frac %.3f (n %d)'%(vv[finite].median().item(),(vv[finite]<1e-8).float().mean().item(),int(finite.sum().item())))
