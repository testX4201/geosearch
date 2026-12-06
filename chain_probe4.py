import torch,random
dev='cuda'
torch.set_default_dtype(torch.float64)
def probe(nchains=500,nbatch=256,seed0=0):
    random.seed(seed0)
    n=nbatch
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    base={'A':pts[:,0],'B':pts[:,1],'C':pts[:,2],'D':pts[:,3]}
    def circ2nd(P,Q):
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
    def refl(P,L1,L2):
        # reflect P across line L1L2
        d=L2-L1
        dd=(d*d).sum(-1,keepdim=True).clamp(min=1e-12)
        t=((P-L1)*d).sum(-1,keepdim=True)/dd
        foot=L1+t*d
        return 2*foot-P
    def build(depth,oncirc_allowed):
        """returns tree,point,oncircle(bool); semantic constraints enforced"""
        if depth==0 or random.random()<0.3:
            k=random.choice(list(base));return (k,),base[k],True
        ops=['meet','sec','refl']
        op=random.choice(ops)
        if op=='sec':
            # need X on circle, line XY non-chord
            t1,p1,on1=build(depth-1,True)
            t2,p2,on2=build(depth-1,True)
            if on1 and not on2:
                return ('sec',t1,t2),circ2nd(p1,p2),True
            if on2 and not on1:
                return ('sec',t2,t1),circ2nd(p2,p1),True
            if on1 and on2 and t1!=t2:
                # chord — second intersection trivial; disallow by returning p1 copy hmm — treat as invalid deep op, but keep as degenerate
                return ('secdeg',t1,t2),circ2nd(p1,p2),True
            # both off circle — invalid, fallback meet-ish
            return build(depth-1 if depth>1 else 0,oncirc_allowed)
        if op=='refl':
            t1,p1,_=build(depth-1,True)
            t2,p2,_=build(depth-1,True)
            t3,p3,_=build(depth-1,True)
            pr=sorted([t2,t3])
            return ('refl',t1,pr[0],pr[1]),refl(p1,p2,p3),False
        t1,p1,_=build(depth-1,True);t2,p2,_=build(depth-1,True)
        t3,p3,_=build(depth-1,True);t4,p4,_=build(depth-1,True)
        pr=sorted([(min(t1,t2),max(t1,t2)),(min(t3,t4),max(t3,t4))])
        return ('meet',pr[0],pr[1]),lineX(p1,p2,p3,p4),False
    trees={}
    tries=0
    while len(trees)<nchains and tries<nchains*6:
        tries+=1
        t,p,on=build(random.choice([2,3]),True)
        sig=hash(t)
        if sig in trees: continue
        finite=torch.isfinite(p).all(-1)
        if finite.float().mean()<0.95: continue
        trees[sig]=(t,p,on)
    print('distinct chains:',len(trees),flush=True)
    def coinc(P,Q):
        r=torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9)
        r=torch.where(torch.isfinite(r),r,torch.full_like(r,99.0))
        return r
    sigs=list(trees)
    Pall=torch.stack([trees[s][1] for s in sigs],0)  # (nc,n,2)
    nc=len(sigs)
    # pairwise coincidence fractions batched: for each pair compute fraction of configs with reldev<1e-9
    hits=[]
    B=64
    for i0 in range(0,nc,B):
        Pi=Pall[i0:i0+B]  # (b,n,2)
        # compare against all j>i
        diff=Pi.unsqueeze(1)-Pall.unsqueeze(0)  # (b,nc,n,2)
        no=torch.norm(diff,dim=-1)
        sc=torch.norm(Pall,dim=-1).unsqueeze(0)+1e-9
        rel=no/sc
        rel=torch.where(torch.isfinite(rel),rel,torch.full_like(rel,99.0))
        frac=(rel<1e-9).float().mean(-1)  # (b,nc)
        for bi in range(frac.shape[0]):
            i=i0+bi
            js=torch.nonzero(frac[bi]>0.9).flatten().tolist()
            for j in js:
                if j>i:
                    hits.append((i,j,frac[bi,j].item(),str(trees[sigs[i]][0])[:60],str(trees[sigs[j]][0])[:60]))
    print('exact cross-structure coincidences:',len(hits),flush=True)
    # filter out secdeg trivialities
    realhits=[h for h in hits if 'secdeg' not in h[3] and 'secdeg' not in h[4]]
    print('non-secdeg hits:',len(realhits),flush=True)
    for h in realhits[:6]:
        print('  ',h[3],'<->',h[4],flush=True)
    print('CHAIN4DONE',flush=True)
probe()
