import torch,random
dev='cuda'
torch.set_default_dtype(torch.float64)
def lineX(P1,P2,P3,P4):
    d=P2-P1;e=P4-P3
    Mt=torch.zeros(P1.shape[0],2,2,device=dev)
    Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
    det=Mt[:,0,0]*Mt[:,1,1]-Mt[:,1,0]*Mt[:,0,1]
    rhs=P3-P1
    sd=det.clamp(min=1e-300)*torch.where(det.abs()<1e-9,torch.ones_like(det),det.sign())
    # cramer manually with safe denom
    den=torch.where(det.abs()<1e-9,torch.ones_like(det),det)
    s0=(rhs[:,0]*Mt[:,1,1]-rhs[:,1]*Mt[:,0,1])/den
    out=P1+s0.unsqueeze(-1)*d
    bad=(det.abs()<1e-9).unsqueeze(-1)
    out=torch.where(bad,torch.full_like(out,float('nan')),out)
    return out
def coinc(P,Q):
    return torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9)
def probe(nchains=400,nbatch=256,seed0=0):
    """canonicalized: build chains as trees; dedupe by structural signature;
    test coincidences only between STRUCTURALLY DIFFERENT chains."""
    random.seed(seed0)
    n=nbatch
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    base={'A':pts[:,0],'B':pts[:,1],'C':pts[:,2],'D':pts[:,3]}
    def build(depth):
        """returns (tree, point) with canonical tree ordering"""
        if depth==0 or random.random()<0.3:
            k=random.choice(list(base));return (k,),base[k]
        op=random.choice(['meet','mid'])
        if op=='mid':
            t1,p1=build(depth-1);t2,p2=build(depth-1)
            key=('mid',min(t1,t2),max(t1,t2))
            return key,(p1+p2)/2
        t1,p1=build(depth-1);t2,p2=build(depth-1);t3,p3=build(depth-1);t4,p4=build(depth-1)
        # canonicalize line order
        l1,l2=sorted([t1,t2]),sorted([t3,t4])
        pr=sorted([(min(t1,t2),max(t1,t2)),(min(t3,t4),max(t3,t4))])
        key=('meet',pr[0],pr[1])
        return key,lineX(p1,p2,p3,p4)
    trees={}
    tries=0
    while len(trees)<nchains and tries<nchains*4:
        tries+=1
        t,p=build(random.choice([2,3]))
        sig=hash(t)
        if sig in trees: continue
        # validity: point finite and not degenerate
        finite=torch.isfinite(p).all(-1)
        if finite.float().mean()<0.9: continue
        trees[sig]=(t,p)
    print('distinct structural chains:',len(trees),flush=True)
    # pairwise exact coincidences across DIFFERENT structures
    items=list(trees.items())
    hits=[]
    sigs=list(trees)
    for i in range(len(sigs)):
        for j in range(i+1,len(sigs)):
            c=coinc(trees[sigs[i]][1],trees[sigs[j]][1])
            frac=(c<1e-9).float().mean().item()
            if frac>0.9:
                hits.append((i,j,frac))
    print(f'exact coincident structurally-distinct pairs: {len(hits)}',flush=True)
    for i,j,f in hits[:5]:
        print('  pair',f,trees[sigs[i]][0] if len(str(trees[sigs[i]][0]))<80 else str(trees[sigs[i]][0])[:80],'<->',str(trees[sigs[j]][0])[:80],flush=True)
    print('CHAIN2DONE',flush=True)
probe()
