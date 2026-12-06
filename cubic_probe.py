import torch,time,sys
exec(open('cubic_machine.py').read().split('def test')[0])
dev='cuda'
def probe(nbatch=512,nb=6,seed0=0):
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    n=nbatch
    # object battery builder on cyclic quad
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        rhs=P3-P1
        sol=torch.linalg.solve(Mt,rhs.unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    def cc3(P1,P2,P3):
        M=torch.stack([torch.cat([P1,torch.ones(n,1,device=dev)],-1),torch.cat([P2,torch.ones(n,1,device=dev)],-1),torch.cat([P3,torch.ones(n,1,device=dev)],-1)],1)
        rhs=-(torch.stack([P1,P2,P3],1)**2).sum(-1)
        sol=torch.linalg.solve(M,rhs.unsqueeze(-1)).squeeze(-1)
        f,g,h=sol[:,0],sol[:,1],sol[:,2]
        ctr=torch.stack([-f/2,-g/2],-1)
        return ctr
    res={}
    t0=time.time()
    for bb in range(nb):
        th=torch.rand(n,4,device=dev,generator=gen)*6.2832
        pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
        H,O,Gc=tri_objects(E,F,G)
        # battery of additional candidate points
        def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
        batt={}
        batt['mE']=(E+F)/2*0+(E+G)/2  # placeholders — build genuine ones
        batt['midEF']=(E+F)/2;batt['midEG']=(E+G)/2;batt['midFG']=(F+G)/2
        batt['midAB']=(A+B)/2;batt['midCD']=(C+D)/2;batt['midAD']=(A+D)/2;batt['midBC']=(B+C)/2;batt['midAC']=(A+C)/2;batt['midBD']=(B+D)/2
        # orthocenters of vertex triangles
        for nm,tt in [('hABC',(A,B,C)),('hABD',(A,B,D)),('hACD',(A,C,D)),('hBCD',(B,C,D))]:
            batt[nm]=tri_objects(*tt)[0]
        # anticenter / reflections
        batt['reflO_EF']=2*(E+F)/2-O  # reflection of O across midEF
        batt['reflOmidEF']=(E+F)-O
        # circumcenters of vertex triangles
        for nm,tt in [('oABC',(A,B,C)),('oABD',(A,B,D)),('oACD',(A,C,D)),('oBCD',(B,C,D))]:
            batt[nm]=cc3(*tt)
        # diagonal triangle centroid already Gc
        batt['Gcefg']=Gc
        # the defining-9 cubic
        pts9=torch.stack([E,F,G,H,A,B,C,D,O],1)
        coeff=cubic_coeffs(pts9)
        for nm,P in batt.items():
            v=eval_cubic(coeff,P).abs()
            sc=coeff.abs().max(-1).values*(P.abs().max(-1).values+1)**3
            rel=(v/sc.clamp(min=1e-30))
            res.setdefault(nm,[]).append(rel)
        print('batch',bb,flush=True)
    print('results (frac configs exact at 1e-9):',flush=True)
    for nm,rr in res.items():
        R=torch.cat(rr)
        print(f'  {nm}: exact-frac {(R<1e-9).float().mean().item():.3f} med {R.median().item():.2e}',flush=True)
    print('PROBEDONE',flush=True)
if __name__=='__main__':
    probe()
