exec(open("gpu_g1.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np

def transfer(base,dirv,length,A,D,C):
    dirv=dirv/(torch.norm(dirv,dim=-1,keepdim=True)+1e-300)
    length=length.unsqueeze(-1) if length.dim()==1 else length
    cand1=base+dirv*length
    cand2=base-dirv*length
    ad=D-A
    def side(X):
        return cr(ad,X-A)
    sC=side(C)
    s1=side(cand1)
    pick=(s1*sC)<0
    E=torch.where(pick.unsqueeze(-1),cand1,cand2)
    both=(s1*sC>0)&((side(cand2)*sC)>0)
    E=torch.where(both.unsqueeze(-1),cand1,E)
    return E

def perp_bisX(P1,P2,Q1,Q2):
    def pb(R1,R2):
        mid=(R1+R2)/2
        dd=R2-R1
        n=torch.stack([-dd[...,1],dd[...,0]],dim=-1)
        return mid,mid+n
    m1a,m1b=pb(P1,P2)
    m2a,m2b=pb(Q1,Q2)
    return lineX_t(m1a,m1b,m2a,m2b)

def mutation_scan():
    g=torch.Generator(device='cpu').manual_seed(12)
    init=torch.rand(2048,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(2048,1),init],dim=1).to(dev)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[gaps>0.25]
    pts=mkquad_t(ts)
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    O=torch.zeros_like(A)
    lenAC=torch.norm(C-A,dim=-1)
    lenBD=torch.norm(D-B,dim=-1)
    lenAB=torch.norm(B-A,dim=-1)
    lenCD=torch.norm(D-C,dim=-1)
    lenAD=torch.norm(A-D,dim=-1)
    lenBC=torch.norm(C-B,dim=-1)
    lens={'AC':lenAC,'BD':lenBD,'AB':lenAB,'CD':lenCD,'AD':lenAD,'BC':lenBC}
    dirs={'AB':B-A,'CD':D-C,'AD':D-A,'BC':C-B,'AC':C-A,'BD':D-B}
    res={}
    for lname in lens:
        for dname in dirs:
            try:
                E=transfer(D,dirs[dname],lens[lname],A,D,C)
                F=transfer(A,dirs[dname],lens[lname],A,D,C)
                X=perp_bisX(B,C,E,F)
                devv=(torch.norm(X,dim=-1)-1.0).abs()
                vv=torch.nan_to_num(devv,nan=9.0)
                frac=(vv<1e-8).float().mean().item()
                if frac>0.5:
                    res['E:D-dir%s-len%s_F:A-same'%(dname,lname)]=(frac,vv.median().item())
            except Exception as ex:
                pass
    print('transfer-mutations hitting on-circle unconditional:',res if res else 'NONE')
    # asymmetric mutations: E uses len1, F uses len2 — test a few natural pairs with orig dirs
    pairs=[('AC','BD'),('BD','AC'),('AC','AC')]
    for l1,l2 in pairs:
        E=transfer(D,B-A,lens[l1],A,D,C)  # dir AB
        F=transfer(A,D-C,lens[l2],A,D,C)  # dir CD
        X=perp_bisX(B,C,E,F)
        devv=(torch.norm(X,dim=-1)-1.0).abs()
        vv=torch.nan_to_num(devv,nan=9.0)
        print('orig-dirs lenE%s lenF%s: frac %.3f med %.1e'%(l1,l2,(vv<1e-8).float().mean().item(),vv.median().item()))
mutation_scan()
