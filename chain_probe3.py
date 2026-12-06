import torch,random
dev='cuda'
torch.set_default_dtype(torch.float64)
def probe(nchains=400,nbatch=256,seed0=0):
    """geometric-op chains: second intersection of line PQ with circumcircle (unit circle).
    dedupe structurally; test cross-structure exact coincidences."""
    random.seed(seed0)
    n=nbatch
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    base={'A':pts[:,0],'B':pts[:,1],'C':pts[:,2],'D':pts[:,3]}
    def circ2nd(P,Q,notP):
        # line through P,Q meets unit circle again; P assumed on circle
        d=Q-P
        dd=(d*d).sum(-1,keepdim=True).clamp(min=1e-12)
        t=-2*(P*d).sum(-1,keepdim=True)/dd
        return P+t*d
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        det=Mt[:,0,0]*Mt[:,1,1]-Mt[:,1,0]*Mt[:,0,1]
        rhs=P3-P1
        den=torch.where(det.abs()<1e-9,torch.ones_like(det),det)
        s0=(rhs[:,0]*Mt[:,1,1]-rhs[:,1]*Mt[:,0,1])/den
        out=P1+s0.unsqueeze(-1)*d
        bad=(det.abs()<1e-9).unsqueeze(-1)
        return torch.where(bad,torch.full_like(out,float('nan')),out)
    def build(depth):
        if depth==0 or random.random()<0.35:
            k=random.choice(list(base));return (k,),base[k],(k in 'ABCD')
        op=random.choice(['meet','sec']) if depth>0 else 'meet'
        if op=='sec':
            # second intersection of line through two built points with circle — need one on circle
            t1,p1,on1=build(depth-1);t2,p2,on2=build(depth-1)
            key=('sec',min(t1,t2),max(t1,t2))
            if on1:
                return key,circ2nd(p1,p2,True),True
            return key,circ2nd(p2,p1,True),True
        t1,p1,_=build(depth-1);t2,p2,_=build(depth-1);t3,p3,_=build(depth-1);t4,p4,_=build(depth-1)
        pr=sorted([(min(t1,t2),max(t1,t2)),(min(t3,t4),max(t3,t4))])
        return ('meet',pr[0],pr[1]),lineX(p1,p2,p3,p4),False
    trees={}
    tries=0
    while len(trees)<nchains and tries<nchains*5:
        tries+=1
        t,p,on=build(random.choice([2,3]))
        sig=hash(t)
        if sig in trees: continue
        finite=torch.isfinite(p).all(-1)
        if finite.float().mean()<0.95: continue
        trees[sig]=(t,p)
    print('distinct chains:',len(trees),flush=True)
    def coinc(P,Q):
        r=torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9)
        r=torch.where(torch.isfinite(r),r,torch.full_like(r,99.0))
        return r
    sigs=list(trees)
    hits=[]
    for i in range(len(sigs)):
        for j in range(i+1,len(sigs)):
            c=coinc(trees[sigs[i]][1],trees[sigs[j]][1])
            frac=(c<1e-9).float().mean().item()
            if frac>0.9:
                hits.append((i,j,frac))
    print('exact cross-structure coincidences:',len(hits),flush=True)
    for i,j,f in hits[:6]:
        print('  ',str(trees[sigs[i]][0])[:70],'<->',str(trees[sigs[j]][0])[:70],flush=True)
    print('CHAIN3DONE',flush=True)
probe()
