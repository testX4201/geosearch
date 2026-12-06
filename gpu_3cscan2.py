import torch,time,sys
dev='cuda'
torch.set_default_dtype(torch.float64)
def cc_line2nd(c,r,P,Q):
    """line PQ meets circle (c,r) at two pts; return both (caller picks)."""
    d=Q-P
    dn=torch.norm(d,dim=-1,keepdim=True).clamp(min=1e-12)
    d=d/dn
    f=P-c
    b=(f*d).sum(-1)
    cc=(f*f).sum(-1)-r*r
    disc=b*b-cc
    ok=disc>1e-10
    s=torch.sqrt(disc.clamp(min=0))
    return P+(-b+s).unsqueeze(-1)*d, P+(-b-s).unsqueeze(-1)*d, ok
def lineX(P1,P2,P3,P4):
    d=P2-P1;e=P4-P3
    M=torch.stack([torch.cat([d.unsqueeze(-1),-e.unsqueeze(-1)],-1)],1).squeeze(1)
    # solve [d,-e][s,t]=P3-P1 batched
    Mt=torch.zeros(P1.shape[0],2,2,device=dev)
    Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
    rhs=P3-P1
    det=Mt[:,0,0]*Mt[:,1,1]-Mt[:,1,0]*Mt[:,0,1]
    ok=det.abs()>1e-9
    sol=torch.linalg.solve(Mt,rhs.unsqueeze(-1)).squeeze(-1)
    return P1+sol[:,0].unsqueeze(-1)*d, ok
def concyc4(P1,P2,P3,P4):
    x=torch.stack([P1,P2,P3,P4],1)
    xx=(x*x).sum(-1)
    M=torch.stack([x[...,0],x[...,1],xx,torch.ones_like(xx)],-1)
    detv=torch.linalg.det(M)
    scale=(xx.abs().max(1).values+1)
    return detv.abs()/scale**2, detv
def scan(nbatch=512,nb=40,seed0=100):
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    t0=time.time();tot=0
    hitcount={}
    for bb in range(nb):
        n=nbatch
        cs=[torch.rand(n,2,device=dev,generator=gen)*2-1 for _ in range(3)]
        rs=[torch.rand(n,device=dev,generator=gen)*0.7+0.6 for _ in range(3)]
        # one point on each circle: A on c1, B on c2, Cc on c3
        def randon(k):
            th=torch.rand(n,device=dev,generator=gen)*6.2832
            return cs[k]+rs[k].unsqueeze(-1)*torch.stack([torch.cos(th),torch.sin(th)],-1)
        A=randon(0);B=randon(1);Cc=randon(2)
        # transversal cycle: line AB meets c1 again at A1, c2 again at B1
        # line BCc meets c2 again at B2, c3 again at C1; line CcA meets c3 again at C2, c1 again at A2
        def second(c,r,P,Q,start):
            p1,p2,ok=cc_line2nd(c,r,P,Q)
            # choose the intersection farther from 'start' point (the 'again' point)
            d1=torch.norm(p1-start,dim=-1);d2=torch.norm(p2-start,dim=-1)
            pick=torch.where((d2>d1).unsqueeze(-1),p2,p1)
            return pick,ok
        A1,o1=second(cs[0],rs[0],A,B,A)
        B1,o2=second(cs[1],rs[1],A,B,B)
        B2,o3=second(cs[1],rs[1],B,Cc,B)
        C1,o4=second(cs[2],rs[2],B,Cc,Cc)
        C2,o5=second(cs[2],rs[2],Cc,A,Cc)
        A2,o6=second(cs[0],rs[0],Cc,A,A)
        okall=o1&o2&o3&o4&o5&o6
        # scan battery: concyclic quartets among the 6 second-intersection points + A,B,Cc
        objs={'A1':A1,'B1':B1,'B2':B2,'C1':C1,'C2':C2,'A2':A2,'A':A,'B':B,'C':Cc}
        from itertools import combinations
        keys=list(objs)
        for combo in combinations(keys,4):
            # skip trivially-coconcyclic: same-circle triples
            on1={'A','A1','A2'};on2={'B','B1','B2'};on3={'C','C1','C2'}
            s=set(combo)
            if len(s&on1)>=3 or len(s&on2)>=3 or len(s&on3)>=3: continue
            reld,_=concyc4(*[objs[k] for k in combo])
            z=((reld<1e-8)&okall).sum().item()
            hitcount.setdefault(combo,[0,0])
            hitcount[combo][0]+=z;hitcount[combo][1]+=okall.sum().item()
        tot+=n
        if bb%10==0: print(f'b {bb} rate {tot/(time.time()-t0):.1f}',flush=True)
    print('scan done, analyzing',flush=True)
    for combo,(z,nn) in sorted(hitcount.items(),key=lambda kv:-kv[1][0]):
        if nn and z/nn>0.5 and z>50:
            print('HIT',combo,z,'/',nn,flush=True)
    print('DONE3C2',tot,flush=True)
if __name__=='__main__':
    scan(nb=int(sys.argv[1]) if len(sys.argv)>1 else 40)
