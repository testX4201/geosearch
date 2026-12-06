import torch
exec(open('isog_machine.py').read().split('def test_isog')[0])
dev='cuda'
torch.set_default_dtype(torch.float64)
def probe2(nbatch=512,nb=8,seed0=0):
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    n=nbatch
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    def coldev(P,Q,R):
        d=Q-P;e=R-P
        cr=d[...,0]*e[...,1]-d[...,1]*e[...,0]
        return cr.abs()/(torch.norm(d,dim=-1)*torch.norm(e,dim=-1)).clamp(min=1e-12)
    def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
    hits={}
    for bb in range(nb):
        th=torch.rand(n,4,device=dev,generator=gen)*6.2832
        pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
        # orthocenter of EFG
        H=lineX(E,E+perp(G-F),F,F+perp(G-E))
        O=torch.zeros_like(A)
        midEF=(E+F)/2;midAC=(A+C)/2;midBD=(B+D)/2
        # test objects: vertices, midpoints, orthocenters of vertex triangles
        objs={'A':A,'B':B,'C':C,'D':D,'midAC':midAC,'midBD':midBD,'O':O}
        pivots={'H':H,'O':O,'midEF':midEF}
        res={}
        for pn,P in pivots.items():
            for on,X in objs.items():
                Xs=isogonal(X,E,F,G)
                z=coldev(X,Xs,P)
                res.setdefault((pn,on),[]).append(z)
        for k,v in res.items():
            hits.setdefault(k,[]).extend(v)
    print('pivotal membership medians (small = on cubic):',flush=True)
    for k,v in sorted(hits.items(),key=lambda kv:torch.cat(kv[1]).median()):
        t=torch.cat(v)
        print(f'  pivot {k[0]} obj {k[1]}: med {t.median():.2e} frac<1e-9 {(t<1e-9).float().mean():.2f}',flush=True)
    print('ISOG2DONE',flush=True)
probe2()
