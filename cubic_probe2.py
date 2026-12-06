import torch,sys
exec(open('cubic_machine.py').read().split('def test')[0])
dev='cuda'
def probe2(nbatch=512,nb=6,seed0=0):
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    n=nbatch
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    acc={}
    for bb in range(nb):
        th=torch.rand(n,4,device=dev,generator=gen)*6.2832
        pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
        H,O,Gc=tri_objects(E,F,G)
        hs={nm:tri_objects(*tt)[0] for nm,tt in [('hABC',(A,B,C)),('hABD',(A,B,D)),('hACD',(A,C,D)),('hBCD',(B,C,D))]}
        # probe a family of 9-point defining sets; test what else lies on them
        fams={
          'EFG+ABCD+hABC+hABD': ([E,F,G,A,B,C,D,hs['hABC'],hs['hABD']], {'hACD':hs['hACD'],'hBCD':hs['hBCD'],'H':H,'O':O}),
          'EFGH+ABCD+midEF': ([E,F,G,H,A,B,C,D,(E+F)/2], {'O':O,'midEG':(E+G)/2,'midFG':(F+G)/2,'hABC':hs['hABC']}),
        }
        for fname,(nine,testset) in fams.items():
            pts9=torch.stack(nine,1)
            coeff=cubic_coeffs(pts9)
            for nm,P in testset.items():
                v=eval_cubic(coeff,P).abs()
                sc=coeff.abs().max(-1).values*(P.abs().max(-1).values+1)**3
                rel=v/sc.clamp(min=1e-30)
                acc.setdefault(fname+'|'+nm,[]).append(rel)
    for k,rr in acc.items():
        R=torch.cat(rr)
        print(f'{k}: exact-frac {(R<1e-9).float().mean().item():.3f} med {R.median().item():.2e}',flush=True)
    print('PROBE2DONE',flush=True)
if __name__=='__main__':
    probe2()
