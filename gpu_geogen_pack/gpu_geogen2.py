"""GPU-GeoGen v2: program-storing batched construction + fp64 replay verification."""
import torch, numpy as np, itertools, sys, time
from collections import Counter
dev='cuda'

def inter_ll_t(l1,l2):
    a1,b1,c1=l1[...,0],l1[...,1],l1[...,2]
    a2,b2,c2=l2[...,0],l2[...,1],l2[...,2]
    x=b1*c2-b2*c1; y=c1*a2-c2*a1; w=a1*b2-a2*b1
    w=torch.where(w.abs()<1e-12,torch.full_like(w,1e-12),w)
    return torch.stack([x/w,y/w],dim=-1)
def line_pp_t(p,q):
    a=p[...,1]-q[...,1]; b=q[...,0]-p[...,0]; c=p[...,0]*q[...,1]-q[...,0]*p[...,1]
    n=(a*a+b*b).sqrt().clamp_min(1e-12)
    return torch.stack([a/n,b/n,c/n],dim=-1)
def circ3_t(p,q,r):
    d=2*(p[...,0]*(q[...,1]-r[...,1])+q[...,0]*(r[...,1]-p[...,1])+r[...,0]*(p[...,1]-q[...,1]))
    d=torch.where(d.abs()<1e-12,torch.full_like(d,1e-12),d)
    p2=(p*p).sum(-1);q2=(q*q).sum(-1);r2=(r*r).sum(-1)
    ux=(p2*(q[...,1]-r[...,1])+q2*(r[...,1]-p[...,1])+r2*(p[...,1]-q[...,1]))/d
    uy=(p2*(r[...,0]-q[...,0])+q2*(p[...,0]-r[...,0])+r2*(q[...,0]-p[...,0]))/d
    c=torch.stack([ux,uy],dim=-1)
    return c,((c-p)**2).sum(-1).sqrt()
def ortho3_t(p,q,r):
    d1=r-q; d2=r-p
    a1=torch.stack([-d1[...,1],d1[...,0]],dim=-1)
    a2=torch.stack([-d2[...,1],d2[...,0]],dim=-1)
    return inter_ll_t(line_pp_t(p,p+a1),line_pp_t(q,q+a2))
def incenter3_t(p,q,r):
    a=((q-r)**2).sum(-1).sqrt(); b=((p-r)**2).sum(-1).sqrt(); c=((p-q)**2).sum(-1).sqrt()
    s=(a+b+c).clamp_min(1e-12)
    return (a.unsqueeze(-1)*p+b.unsqueeze(-1)*q+c.unsqueeze(-1)*r)/s.unsqueeze(-1)
def proj_t(pt,ln):
    a,b,c=ln[...,0],ln[...,1],ln[...,2]
    d=(a*pt[...,0]+b*pt[...,1]+c)/(a*a+b*b).clamp_min(1e-12)
    return pt-torch.stack([d*a,d*b],dim=-1)
def refl_t(pt,ln):
    a,b,c=ln[...,0],ln[...,1],ln[...,2]
    d=(a*pt[...,0]+b*pt[...,1]+c)/(a*a+b*b).clamp_min(1e-12)
    return pt-2*torch.stack([d*a,d*b],dim=-1)

def gather(obj,idx):
    return obj.gather(1,idx.view(-1,1,1).expand(-1,1,obj.shape[-1])).squeeze(1)

def gen_programs(B,T,seed):
    rng=np.random.default_rng(seed)
    ops=np.zeros((B,T),dtype=np.int64)
    pargs=np.zeros((B,T,3),dtype=np.int64)
    largs=np.zeros((B,T,2),dtype=np.int64)
    lj=np.zeros((B,T,2),dtype=np.int64)
    for step in range(T):
        cur_n=4+step;cur_nl=6+step
        ops[:,step]=rng.integers(0,9,B)
        pargs[:,step]=rng.integers(0,cur_n,(B,3))
        largs[:,step]=rng.integers(0,cur_nl,(B,2))
        lj[:,step]=rng.integers(0,cur_n+1,(B,2))
    return ops,pargs,largs,lj

def execute(ops,pargs,largs,lj,kind,seed,device,dt):
    B,T=ops.shape
    torch.manual_seed(seed+999)
    ops_t=torch.tensor(ops,device=device)
    pa=torch.tensor(pargs,device=device);la=torch.tensor(largs,device=device);ljt=torch.tensor(lj,device=device)
    if kind=='cyclic':
        ang=torch.sort(torch.rand(B,4,device=device,dtype=dt)*6.283185307,dim=1).values
        pts=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    else:
        ang=torch.sort(torch.rand(B,4,device=device,dtype=dt)*6.283185307,dim=1).values
        rad=0.7+0.6*torch.rand(B,4,device=device,dtype=dt)
        pts=torch.stack([rad*torch.cos(ang),rad*torch.sin(ang)],dim=-1)
    maxpts=4+T
    P=torch.zeros(B,maxpts,2,device=device,dtype=dt);P[:,:4]=pts
    Pv=torch.ones(B,maxpts,dtype=torch.bool,device=device)
    Pan=torch.zeros(B,maxpts,dtype=torch.long,device=device)
    for i in range(4):Pan[:,i]=1<<i
    par=torch.full((B,maxpts,3),-1,dtype=torch.long,device=device)  # immediate parents
    nlines0=6
    L=torch.zeros(B,nlines0+T,3,device=device,dtype=dt)
    Lan=torch.zeros(B,nlines0+T,dtype=torch.long,device=device)
    sides=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    Lv=torch.ones(B,nlines0+T,dtype=torch.bool,device=device)
    for li,(i,j) in enumerate(sides):
        L[:,li]=line_pp_t(P[:,i],P[:,j]);Lan[:,li]=(1<<i)|(1<<j)
    for step in range(T):
        cur_n=4+step;cur_nl=nlines0+step
        op=ops_t[:,step]
        i1,i2,i3=pa[:,step,0]%cur_n,pa[:,step,1]%cur_n,pa[:,step,2]%cur_n
        l1i,l2i=la[:,step,0]%cur_nl,la[:,step,1]%cur_nl
        p1,p2,p3=gather(P[:,:cur_n],i1),gather(P[:,:cur_n],i2),gather(P[:,:cur_n],i3)
        ln1,ln2=gather(L[:,:cur_nl],l1i),gather(L[:,:cur_nl],l2i)
        a1=Pan.gather(1,i1.view(-1,1)).squeeze(1);a2=Pan.gather(1,i2.view(-1,1)).squeeze(1);a3=Pan.gather(1,i3.view(-1,1)).squeeze(1)
        la1=Lan.gather(1,l1i.view(-1,1)).squeeze(1);la2=Lan.gather(1,l2i.view(-1,1)).squeeze(1)
        res={};anc={};prt={}
        res[0]=inter_ll_t(ln1,ln2);anc[0]=la1|la2;prt[0]=torch.stack([-l1i-1,-l2i-1,torch.full_like(l1i,-1)],dim=-1)
        res[1]=(p1+p2)/2;anc[1]=a1|a2;prt[1]=torch.stack([i1,i2,torch.full_like(i1,-1)],dim=-1)
        res[2]=ortho3_t(p1,p2,p3);anc[2]=a1|a2|a3;prt[2]=torch.stack([i1,i2,i3],dim=-1)
        res[3]=incenter3_t(p1,p2,p3);anc[3]=a1|a2|a3;prt[3]=torch.stack([i1,i2,i3],dim=-1)
        res[4]=(p1+p2+p3)/3;anc[4]=a1|a2|a3;prt[4]=torch.stack([i1,i2,i3],dim=-1)
        res[5]=proj_t(p1,ln1);anc[5]=a1|la1;prt[5]=torch.stack([i1,-l1i-1,torch.full_like(i1,-1)],dim=-1)
        res[6]=refl_t(p1,ln1);anc[6]=a1|la1;prt[6]=torch.stack([i1,-l1i-1,torch.full_like(i1,-1)],dim=-1)
        cc,_=circ3_t(p1,p2,p3);res[7]=cc;anc[7]=a1|a2|a3;prt[7]=torch.stack([i1,i2,i3],dim=-1)
        # second intersection of line(p1,p2) with circumcircle(p1,p2,p3)
        cen,rad=circ3_t(p1,p2,p3)
        dd=p2-p1;f=p1-cen
        AA=(dd*dd).sum(-1).clamp_min(1e-12);BB=2*(f*dd).sum(-1);CC=(f*f).sum(-1)-rad*rad
        disc=(BB*BB-4*AA*CC).clamp_min(0.)
        sq=disc.sqrt()
        t1=(-BB+sq)/(2*AA);t2=(-BB-sq)/(2*AA)
        x1=p1+t1.unsqueeze(-1)*dd;x2=p1+t2.unsqueeze(-1)*dd
        d1=((x1-p1)**2).sum(-1);d2=((x2-p2)**2).sum(-1)
        # pick the intersection that's not p1 or p2: farthest from both
        res[8]=torch.where((d1>d2).unsqueeze(-1),x2,x1)
        anc[8]=a1|a2|a3;prt[8]=torch.stack([i1,i2,i3],dim=-1)
        # validity: arg points/lines valid + op-specific nondegeneracy
        pv1=Pv.gather(1,i1.view(-1,1)).squeeze(1);pv2=Pv.gather(1,i2.view(-1,1)).squeeze(1);pv3=Pv.gather(1,i3.view(-1,1)).squeeze(1)
        lv1=Lv.gather(1,l1i.view(-1,1)).squeeze(1);lv2=Lv.gather(1,l2i.view(-1,1)).squeeze(1)
        dist_pl=(ln1[...,0]*p1[...,0]+ln1[...,1]*p1[...,1]+ln1[...,2]).abs()
        area=((p2-p1)[...,0]*(p3-p1)[...,1]-(p2-p1)[...,1]*(p3-p1)[...,0]).abs()
        leafd=torch.minimum(torch.minimum(((res[0]-P[:,0])**2).sum(-1),((res[0]-P[:,1])**2).sum(-1)),torch.minimum(((res[0]-P[:,2])**2).sum(-1),((res[0]-P[:,3])**2).sum(-1)))
        vmask={
         0:lv1&lv2&(leafd>1e-4),
         1:pv1&pv2&(i1!=i2),
         2:pv1&pv2&pv3&(area>1e-5),
         3:pv1&pv2&pv3&(area>1e-5),
         4:pv1&pv2&pv3,
         5:pv1&lv1&(dist_pl>1e-4),
         6:pv1&lv1&(dist_pl>1e-4),
         7:pv1&pv2&pv3&(area>1e-5),
         8:pv1&pv2&pv3&(area>1e-5),
        }
        newp=torch.zeros(B,2,device=device,dtype=dt);newa=torch.zeros(B,dtype=torch.long,device=device)
        newv=torch.zeros(B,dtype=torch.bool,device=device)
        newpar=torch.full((B,3),-1,dtype=torch.long,device=device)
        for k in range(9):
            m=(op==k)
            newp=torch.where(m.unsqueeze(-1),res[k],newp)
            newa=torch.where(m,anc[k],newa)
            newv=torch.where(m,vmask[k],newv)
            newpar=torch.where(m.unsqueeze(-1),prt[k],newpar)
        # degenerate args -> nan
        bad=(l1i==l2i)&(op==0)
        bad=bad|((i1==i2)&(op!=0)&(op!=5)&(op!=6))
        bad=bad|((i1==i3)|(i2==i3))&(op>=2)&(op<=4)|(op==7)|(op==8)
        newp=torch.where(bad.unsqueeze(-1),torch.full_like(newp,float('nan')),newp)
        P[:,cur_n]=newp;Pan[:,cur_n]=newa;par[:,cur_n]=newpar;Pv[:,cur_n]=newv
        # new line through two random points
        j1,j2=ljt[:,step,0]%(cur_n+1),ljt[:,step,1]%(cur_n+1)
        q1,q2=gather(P[:,:cur_n+1],j1),gather(P[:,:cur_n+1],j2)
        qa1=Pan.gather(1,j1.view(-1,1)).squeeze(1);qa2=Pan.gather(1,j2.view(-1,1)).squeeze(1)
        qv1=Pv.gather(1,j1.view(-1,1)).squeeze(1);qv2=Pv.gather(1,j2.view(-1,1)).squeeze(1)
        L[:,cur_nl]=line_pp_t(q1,q2);Lan[:,cur_nl]=qa1|qa2
        Lv[:,cur_nl]=qv1&qv2&(((q1-q2)**2).sum(-1)>1e-6)
    return P,Pan,par,L,Lan,Pv

def scan(P,Pan,par,Pv,thresh=5e-5):
    B,Np,_=P.shape
    finite=torch.isfinite(P).all(-1)
    hits=[]
    for (i,j,k) in itertools.combinations(range(Np),3):
        a,b,c=P[:,i],P[:,j],P[:,k]
        v1=b-a;v2=c-a
        cr=(v1[...,0]*v2[...,1]-v1[...,1]*v2[...,0]).abs()
        nv=((v1*v1).sum(-1).sqrt()*(v2*v2).sum(-1).sqrt()).clamp_min(1e-9)
        sc=cr/nv
        near=((a-b)**2).sum(-1).sqrt().clamp_min(1e-9)
        near2=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),((a-c)**2).sum(-1))
        ok=(sc<thresh)&finite[:,i]&finite[:,j]&finite[:,k]&(nv>1e-3)&(near2>1e-4)&Pv[:,i]&Pv[:,j]&Pv[:,k]
        # triviality: subset relations or direct parent links
        ai,aj,ak=Pan[:,i],Pan[:,j],Pan[:,k]
        sub=((ai&aj)==ai)|((ai&aj)==aj)|((ai&ak)==ai)|((ai&ak)==ak)|((aj&ak)==aj)|((aj&ak)==ak)
        # union of leaves must include all 4 vertices for nontriviality
        u=ai|aj|ak
        notall=(u&15)!=15
        ok=ok&(~sub)&(~notall)
        if ok.any():
            for bi in torch.nonzero(ok).flatten().tolist():hits.append(('coll',bi,(i,j,k),float(sc[bi])))
    for (i,j,k,m) in itertools.combinations(range(Np),4):
        a,b,c,d=P[:,i],P[:,j],P[:,k],P[:,m]
        cen,rad=circ3_t(a,b,c)
        err=(((d-cen)**2).sum(-1).sqrt()-rad).abs()/(rad.clamp_min(1e-6))
        fin=finite[:,i]&finite[:,j]&finite[:,k]&finite[:,m]
        near2=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),torch.minimum(((a-d)**2).sum(-1),((b-d)**2).sum(-1)))
        ok=(err<thresh)&fin&(rad<50)&(rad>1e-4)&(near2>1e-4)&Pv[:,i]&Pv[:,j]&Pv[:,k]&Pv[:,m]
        ai,aj,ak,am=Pan[:,i],Pan[:,j],Pan[:,k],Pan[:,m]
        u=ai|aj|ak|am
        notall=(u&15)!=15
        leafonly=(ai<16)&(aj<16)&(ak<16)&(am<16)
        uabc=ai|aj|ak
        sub=((am&uabc)==am)
        # exclude right-angle triviality: if m is projection of something... (skip for now)
        ok=ok&(~sub)&(~leafonly)&(~notall)
        if ok.any():
            for bi in torch.nonzero(ok).flatten().tolist():hits.append(('conc',bi,(i,j,k,m),float(err[bi])))
    return hits

if __name__=='__main__':
    t0=time.time()
    nseed=int(sys.argv[1]) if len(sys.argv)>1 else 4
    kind=sys.argv[2] if len(sys.argv)>2 else 'cyclic'
    allhits=[];progs=[]
    for seed in range(nseed):
        B=8192;T=6
        ops,pargs,largs,lj=gen_programs(B,T,seed)
        P,Pan,par,L,Lan,Pv=execute(ops,pargs,largs,lj,kind,seed,dev,torch.float32)
        hits=scan(P,Pan,par,Pv)
        allhits+=[(h[0],h[1],h[2],h[3],(seed,ops[h[1]],pargs[h[1]],largs[h[1]],lj[h[1]])) for h in hits]
        print("seed",seed,"hits",len(hits),"elapsed",time.time()-t0,flush=True)
    print('total',len(allhits),Counter(h[0] for h in allhits))
    torch.save(allhits,'/tmp/gpu_hits2.pt')
