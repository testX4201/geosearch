import torch,time,random
dev='cuda'
torch.set_default_dtype(torch.float64)
def lineX(P1,P2,P3,P4):
    d=P2-P1;e=P4-P3
    Mt=torch.zeros(P1.shape[0],2,2,device=dev)
    Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
    det=Mt[:,0,0]*Mt[:,1,1]-Mt[:,1,0]*Mt[:,0,1]
    ok=det.abs()>1e-9
    sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
    return P1+sol[:,0].unsqueeze(-1)*d,ok
def coldev(P,Q,R):
    d=Q-P;e=R-P
    cr=d[...,0]*e[...,1]-d[...,1]*e[...,0]
    return cr.abs()/(torch.norm(d,dim=-1)*torch.norm(e,dim=-1)).clamp(min=1e-12)
def coinc(P,Q):
    return torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9)
def probe_chains(nchains=300,nbatch=256,seed0=0):
    """random depth-2..3 construction chains over cyclic quad; pairwise incidence scan among terminal points."""
    random.seed(seed0)
    n=nbatch
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    base={'A':A,'B':B,'C':C,'D':D}
    # helper ops parameterized by object indices in a growing dict
    results={}
    nvalid=0
    terminals=[]
    for ci in range(nchains):
        objs=dict(base)
        keys=list(objs)
        try:
            steps=random.choice([2,3])
            for st in range(steps):
                ks=list(objs)
                op=random.choice(['meet','meet','meet','mid'])
                if op=='meet':
                    a1,b1,c1,d1=[random.choice(ks) for _ in range(4)]
                    P,ok=lineX(objs[a1],objs[b1],objs[c1],objs[d1])
                    objs[f'x{st}']=P
                else:
                    a1,b1=random.sample(ks,2)
                    objs[f'x{st}']=(objs[a1]+objs[b1])/2
            terminals.append(objs[f'x{steps-1}'])
            nvalid+=1
        except Exception:
            continue
    # pairwise incidence: do terminals i,j and base points show collinearity/coincidence beyond chance?
    # control: random points have coldev ~ O(0.1); exact hits at <1e-9 are signal
    hits=0
    tested=0
    for i in range(0,min(nvalid,250),7):
        for j in range(i+1,min(nvalid,250),11):
            tested+=1
            c=coinc(terminals[i],terminals[j])
            if (c<1e-9).float().mean()>0.9:
                hits+=1
    print(f'chain probe: {tested} pairs tested, {hits} coincident-exact pairs',flush=True)
    # collinearity of terminals with base vertices
    colhits=0
    for i in range(0,min(nvalid,250),5):
        for bn,bP in base.items():
            z=(coldev(bP,terminals[i],terminals[(i+1)%min(nvalid,250)])<1e-9).float().mean().item()
    print('CHAINDONE',nvalid,flush=True)
probe_chains()
