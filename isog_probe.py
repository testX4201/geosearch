import torch,time
exec(open('isog_machine.py').read().split('def test_isog')[0])
dev='cuda'
torch.set_default_dtype(torch.float64)
def probe(nbatch=512,nb=8,seed0=0):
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
    def coinc(P,Q):
        return (torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9))<1e-9
    hits={}
    tot=0
    for bb in range(nb):
        th=torch.rand(n,4,device=dev,generator=gen)*6.2832
        pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
        # objects to conjugate wrt EFG
        def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
        mid1=(B+C)/2;mid2=(A+C)/2
        Ocirc=lineX(mid1,mid1+perp(C-B),mid2,mid2+perp(C-A))  # circumcenter ABCD (unit circle center = 0 actually)
        # since unit circle: O=origin
        O=torch.zeros_like(A)
        # Miquel point of complete quadrilateral: second intersection of circles (BCE)(ADF)... use circles through triples
        def cc3(P1,P2,P3):
            M=torch.stack([torch.cat([P1,torch.ones(n,1,device=dev)],-1),torch.cat([P2,torch.ones(n,1,device=dev)],-1),torch.cat([P3,torch.ones(n,1,device=dev)],-1)],1)
            rhs=-(torch.stack([P1,P2,P3],1)**2).sum(-1)
            sol=torch.linalg.solve(M,rhs.unsqueeze(-1)).squeeze(-1)
            ctr=torch.stack([-sol[:,0]/2,-sol[:,1]/2],-1)
            r=torch.norm(ctr-P1,dim=-1)
            return ctr,r
        def cc2nd(c1,r1,c2,r2,shared):
            d=c2-c1;dd=torch.norm(d,dim=-1)
            a=(dd*dd+r1*r1-r2*r2)/(2*dd)
            h=torch.sqrt((r1*r1-a*a).clamp(min=0))
            m=c1+a.unsqueeze(-1)*d/dd.unsqueeze(-1)
            perpv=torch.stack([-d[:,1],d[:,0]],-1)/dd.unsqueeze(-1)
            i1=m+h.unsqueeze(-1)*perpv;i2=m-h.unsqueeze(-1)*perpv
            pick=(torch.norm(i2-shared,dim=-1)>torch.norm(i1-shared,dim=-1)).unsqueeze(-1)
            return torch.where(pick,i2,i1)
        cBCE,rBCE=cc3(B,C,E);cADF,rADF=cc3(A,D,F)
        Miq=cc2nd(cBCE,rBCE,cADF,rADF,E)
        # isogonal conjugates wrt EFG
        objs={'O':O,'Miq':Miq,'midEF':(E+F)/2,'midEG':(E+G)/2,'hABC':None}
        isogs={}
        for nm,P in [('O',O),('Miq',Miq),('midEF',(E+F)/2),('midAC',(A+C)/2),('midBD',(B+D)/2)]:
            try:
                isogs[nm]=isogonal(P,E,F,G)
            except Exception: pass
        # incidence battery: conjugate-object coincidences and collinearities with E,F,G,O,M
        tests=[]
        keys=list(isogs)
        for i in range(len(keys)):
            for j in range(i+1,len(keys)):
                tests.append(('coinc',keys[i],keys[j],coinc(isogs[keys[i]],isogs[keys[j]])))
        # collinearity of isog pairs with fixed classical objects
        for nm,P in isogs.items():
            for onm,ob in [('O',O),('Miq',Miq),('E',E),('G',G)]:
                pass
        # simplest strong test: are any isog objects collinear with two classical points?
        cls={'E':E,'F':F,'G':G,'O':O,'Miq':Miq,'A':A,'B':B}
        ck=list(cls)
        for nm,P in isogs.items():
            for i in range(len(ck)):
                for j in range(i+1,len(ck)):
                    key=('col3',nm,ck[i],ck[j])
                    z=(coldev(cls[ck[i]],cls[ck[j]],P)<1e-9)
                    hits.setdefault(key,[0,0])
                    hits[key][0]+=z.sum().item();hits[key][1]+=n
        for t in tests:
            key=t[:3]
            hits.setdefault(key,[0,0])
            hits[key][0]+=t[3].sum().item();hits[key][1]+=n
        tot+=n
    print('isogonal probe hits (frac>0.5):',flush=True)
    any_hit=False
    for k,(z,nn) in hits.items():
        if z/nn>0.5:
            print('  HIT',k,z,'/',nn,flush=True);any_hit=True
    if not any_hit: print('  none',flush=True)
    print('ISOGDONE',tot,flush=True)
probe()
