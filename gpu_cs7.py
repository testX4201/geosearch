# 2022G3 machine layer + mutation scanner
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def circle_2pt_tang(through1,through2,tangpt,tangdir):
    # circle through through1,through2 tangent to line (tangpt,tangdir) AT tangpt — tangpt may be one of through points
    # center on perpendicular at tangpt; equidistant to through points
    n=torch.stack([-tangdir[...,1],tangdir[...,0]],dim=-1)
    n=n/(torch.norm(n,dim=-1,keepdim=True)+1e-300)
    # center c = tangpt + s n; solve |c-through2|^2=|c-tangpt|^2 if tangpt==through1
    v=tangpt-through2
    sv=-(v*v).sum(-1,keepdim=True)/(2*(n*v).sum(-1,keepdim=True)+1e-300)
    return tangpt+n*sv

def second_isect_line_circle(c,rad,l1,l2,known):
    # intersect line with circle; return the point that is NOT 'known'
    dd=l2-l1
    dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
    f=l1-c
    aa=(dd*dd).sum(-1)
    bb=2*(f*dd).sum(-1)
    cc=(f*f).sum(-1)-rad*rad
    disc=bb*bb-4*aa*cc
    sq=torch.sqrt(torch.clamp(disc,min=0.0))
    t1=(-bb+sq)/(2*aa+1e-300)
    t2=(-bb-sq)/(2*aa+1e-300)
    p1=l1+dd*t1.unsqueeze(-1)
    p2=l1+dd*t2.unsqueeze(-1)
    pick=(torch.norm(p1-known,dim=-1)>torch.norm(p2-known,dim=-1))
    return torch.where(pick.unsqueeze(-1),p1,p2)

def tangent_at(c,pt):
    # tangent line direction at point pt on circle centered c
    r=pt-c
    return torch.stack([-r[...,1],r[...,0]],dim=-1)

def g3machine(pts):
    # encode 2022G3 objects for cyclic ABCD
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    # circle ADQ: through A,D tangent to line AC at A
    cQ=circle_2pt_tang(A,D,A,C-A)
    rQ=torch.norm(A-cQ,dim=-1)
    # Q = second intersection with line AB
    Q=second_isect_line_circle(cQ,rQ,A,B,A)
    # circle BCP: through B,C tangent to line BD at B
    cP=circle_2pt_tang(B,C,B,D-B)
    rP=torch.norm(B-cP,dim=-1)
    P=second_isect_line_circle(cP,rP,A,B,B)
    d['Q']=Q;d['P']=P
    M=(B+C)/2;N=(A+D)/2
    d['Mg3']=M;d['Ng3']=N
    # circle ANQ and tangent at A; circle BMP and tangent at B
    cANQ=circum_t(A,N,Q)
    tA=tangent_at(cANQ,A)
    cBMP=circum_t(B,M,P)
    tB=tangent_at(cBMP,B)
    d['g3tA']=tA  # directions
    d['g3tB']=tB
    # concurrency point: tangent-A-line ∩ CD and tangent-B-line
    X1=lineX_t(A,A+tA,C,D)
    X2=lineX_t(B,B+tB,C,D)
    d['g3dev']=torch.norm(X1-X2,dim=-1)  # should be ~0 — positive control
    # mutation objects: tangents at Q instead of A; at P instead of B
    tQ=tangent_at(cANQ,Q)
    tP=tangent_at(cBMP,P)
    d['g3tQ']=tQ;d['g3tP']=tP
    # tangency at other vertices / circle variants
    cCMQ=circum_t(C,M,Q) if True else None
    d['cCMQtQ']=tangent_at(cCMQ,Q)
    return d

if __name__=='__main__':
    print('dev',dev,flush=True)
    g=torch.Generator(device='cpu').manual_seed(9)
    init=torch.rand(1024,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(1024,1),init],dim=1).to(dev)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[gaps>0.25]
    pts=mkquad_t(ts)
    d=g3machine(pts)
    print('2022G3 machine validation (g3dev should be machine floor):','med %.2e'%d['g3dev'].median().item(),'frac<1e-8 %.3f'%(d['g3dev']<1e-8).float().mean().item())
