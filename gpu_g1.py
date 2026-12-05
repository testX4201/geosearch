# 2024G1 machine: length-transfer construction in cyclic quads
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def transfer_pt(base,dirpt,length,refpt,side_sign):
    # point on line through base parallel to (dirpt-direction) hmm — simpler: line through base with direction dirv
    pass

def g1machine(pts):
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    # E on line through D parallel AB, with DE = AC, E opposite side of AD from C
    dirAB=(B-A)/(torch.norm(B-A,dim=-1,keepdim=True)+1e-300)
    lenAC=torch.norm(C-A,dim=-1,keepdim=True)
    # two candidates: D ± dirAB*lenAC
    cand1=D+dirAB*lenAC
    cand2=D-dirAB*lenAC
    # pick opposite side of AD from C: sign of cross(AD,AX) vs cross(AD,AC)
    ad=D-A
    def side(X):
        return cr(ad,X-A)
    sC=side(C)
    s1=side(cand1)
    pick=(s1*sC)<0  # opposite signs
    E=torch.where(pick.unsqueeze(-1),cand1,cand2)
    # if neither opposite (sC same sign both), fallback cand1
    both=(s1*sC>0)&((side(cand2)*sC)>0)
    E=torch.where(both.unsqueeze(-1),cand1,E)
    d['Eg1']=E
    dirCD=(D-C)/(torch.norm(D-C,dim=-1,keepdim=True)+1e-300)
    lenBD=torch.norm(D-B,dim=-1,keepdim=True)
    cand1=A+dirCD*lenBD
    cand2=A-dirCD*lenBD
    sC=side(C)
    s1=side(cand1)
    pick=(s1*sC)<0
    F=torch.where(pick.unsqueeze(-1),cand1,cand2)
    both=(s1*sC>0)&((side(cand2)*sC)>0)
    F=torch.where(both.unsqueeze(-1),cand1,F)
    d['Fg1']=F
    # perpendicular bisector of BC: line; perp bisector of EF; their intersection on circumcircle?
    def perp_bis(P1,P2):
        mid=(P1+P2)/2
        dd=P2-P1
        n=torch.stack([-dd[...,1],dd[...,0]],dim=-1)
        return mid,mid+n
    m1a,m1b=perp_bis(B,C)
    m2a,m2b=perp_bis(E,F)
    X=lineX_t(m1a,m1b,m2a,m2b)
    d['g1X']=X
    d['g1dev']=(torch.norm(X,dim=-1)-1.0).abs()  # on unit circumcircle?
    return d

if __name__=='__main__':
    print('dev',dev,flush=True)
    g=torch.Generator(device='cpu').manual_seed(12)
    init=torch.rand(2048,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(2048,1),init],dim=1).to(dev)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[gaps>0.25]
    pts=mkquad_t(ts)
    d=g1machine(pts)
    vv=torch.nan_to_num(d['g1dev'],nan=9.0)
    print('2024G1 machine validation (should be machine floor):','med %.2e frac %.3f'%(vv.median().item(),(vv<1e-8).float().mean().item()))
    # diagnostic: how often arc-midpoint T coincidence — check X is the arc midpoint of BC (classical key)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    midarc=(B+C)/2
    midarc=midarc/(torch.norm(midarc,dim=-1,keepdim=True)+1e-300)
    print('X vs BC-arc-midpoint dist med:','%.2e'%torch.norm(d['g1X']-midarc,dim=-1).median().item())
