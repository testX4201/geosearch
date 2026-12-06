"""Isogonal conjugation in triangle EFG + pivotal cubic construction."""
import torch
dev='cuda'
torch.set_default_dtype(torch.float64)
def barycentric(P,A,B,C):
    """batched barycentric coords of P wrt triangle ABC."""
    v0=C-A;v1=B-A;v2=P-A
    d00=(v0*v0).sum(-1);d01=(v0*v1).sum(-1);d11=(v1*v1).sum(-1)
    d20=(v2*v0).sum(-1);d21=(v2*v1).sum(-1)
    den=(d00*d11-d01*d01).clamp(min=1e-30)
    vv=(d11*d20-d01*d21)/den
    ww=(d00*d21-d01*d20)/den
    uu=1-vv-ww
    return torch.stack([uu,ww,vv],-1)  # weights at A,B,C
def cartesian(bary,A,B,C):
    bary=bary/bary.sum(-1,keepdim=True)
    return bary[...,0].unsqueeze(-1)*A+bary[...,1].unsqueeze(-1)*B+bary[...,2].unsqueeze(-1)*C
def isogonal(P,A,B,C):
    """isogonal conjugate: barycentric inverse x:y:z -> a²/x: b²/y: c²/z."""
    a=torch.norm(C-B,dim=-1);b=torch.norm(C-A,dim=-1);c=torch.norm(B-A,dim=-1)
    bc=barycentric(P,A,B,C)
    x,y,z=bc[...,0],bc[...,1],bc[...,2]
    inv=torch.stack([a*a/x,b*b/y,c*c/z],-1)
    return cartesian(inv,A,B,C)
def test_isog():
    gen=torch.Generator(device=dev);gen.manual_seed(0)
    n=128
    A=torch.rand(n,2,device=dev,generator=gen)
    B=torch.rand(n,2,device=dev,generator=gen)
    C=torch.rand(n,2,device=dev,generator=gen)
    P=torch.rand(n,2,device=dev,generator=gen)
    Q=isogonal(P,A,B,C)
    P2=isogonal(Q,A,B,C)
    err=torch.norm(P2-P,dim=-1).median().item()
    print('isogonal involution error (should be ~machine):',err)
    # circumcenter <-> orthocenter check
    # build circumcenter
    def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    mid1=(B+C)/2;mid2=(A+C)/2
    O=lineX(mid1,mid1+perp(C-B),mid2,mid2+perp(C-A))
    H=lineX(A,A+perp(C-B),B,B+perp(C-A))
    Oisog=isogonal(O,A,B,C)
    err2=(torch.norm(Oisog-H,dim=-1)/torch.norm(H,dim=-1).clamp(min=1e-9)).median().item()
    print('isogonal(O)=H rel err (should be ~machine):',err2)
if __name__=='__main__':
    test_isog()
