"""v1 machinery: isogonal cubics of the diagonal triangle EFG in cyclic quads.
Foundation layer: cubic construction, line-cubic intersection, incidences."""
import torch
dev='cuda'
torch.set_default_dtype(torch.float64)
def tri_objects(A,B,C):
    """orthocenter, circumcenter, centroid of triangle ABC (batched)."""
    def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        rhs=P3-P1
        sol=torch.linalg.solve(Mt,rhs.unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    H=lineX(A,A+perp(C-B),B,B+perp(C-A))
    mid1=(B+C)/2;mid2=(A+C)/2
    O=lineX(mid1,mid1+perp(C-B),mid2,mid2+perp(C-A))
    G=(A+B+C)/3
    return H,O,G
def cubic_coeffs(pts9):
    """pts9: (n,9,2) — return cubic coefficient vector (n,10) solving design @ coeff = 0 (null vector)."""
    x=pts9[...,0];y=pts9[...,1]
    M=torch.stack([x**3,x*x*y,x*y*y,y**3,x*x,x*y,y*y,x,y,torch.ones_like(x)],-1)
    # null vector via svd
    u,s,vh=torch.linalg.svd(M)
    return vh[...,-1,:]  # (n,10)
def eval_cubic(coeff,P):
    x=P[...,0];y=P[...,1]
    M=torch.stack([x**3,x*x*y,x*y*y,y**3,x*x,x*y,y*y,x,y,torch.ones_like(x)],-1)
    return (M*coeff).sum(-1)
def test():
    gen=torch.Generator(device=dev);gen.manual_seed(0)
    n=256
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(n,2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        rhs=P3-P1
        sol=torch.linalg.solve(Mt,rhs.unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
    H,O,Gc=tri_objects(E,F,G)
    # the Darboux-ish object: isogonal cubic of EFG with pivot O? 
    # simplest meaningful test: cubic through E,F,G,H + vertices A,B,C,D + one more classical pt — does it pass near anything?
    pts9=torch.stack([E,F,G,H,A,B,C,D,O],1)
    coeff=cubic_coeffs(pts9)
    # check: does this cubic pass through the vertices' reflections, midpoints, etc?
    midAB=(A+B)/2;midCD=(C+D)/2
    for nm,P in [('O',O),('midAB',midAB),('midCD',midCD),('E',E),('H',H)]:
        v=eval_cubic(coeff,P).abs()
        sc=(coeff.abs().max(-1).values*(P.abs().max(-1).values+1)**3)
        print(nm,'median scaled eval', (v/sc).median().item())
if __name__=='__main__':
    test()
