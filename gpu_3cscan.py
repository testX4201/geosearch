import torch,time,sys
dev='cuda'
torch.set_default_dtype(torch.float64)
def cc_line2nd_batch(c,r,P,Q):
    # P,Q: (n,2); circle centers c (n,2) radii r (n,). returns both intersection points
    d=Q-P
    dn=torch.norm(d,dim=-1,keepdim=True).clamp(min=1e-12)
    d=d/dn
    f=P-c
    b=(f*d).sum(-1)
    cc=(f*f).sum(-1)-r*r
    disc=b*b-cc
    ok=disc>1e-12
    s=torch.sqrt(disc.clamp(min=0))
    p1=P+(-b+s).unsqueeze(-1)*d
    p2=P+(-b-s).unsqueeze(-1)*d
    return p1,p2,ok
def randcirc(n,gen,shared=None):
    c=torch.rand(n,2,device=dev,generator=gen)*2-1
    if shared is not None:
        r=torch.norm(c-shared,dim=-1)*torch.rand(n,device=dev,generator=gen)*0.5+torch.norm(c-shared,dim=-1)*0.55
    else:
        r=torch.rand(n,device=dev,generator=gen)*0.8+0.5
    return c,r
def scan3c(nbatch=512,nb=40,seed0=0):
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    t0=time.time();tot=0;hits=[]
    for b in range(nb):
        # three circles pairwise intersecting: construct via three shared-ish configs
        # simpler: pick 3 random circles, points A,B on c1, C,D on c2, E,F on c3
        n=nbatch
        cs=[];rs=[]
        for k in range(3):
            c=torch.rand(n,2,device=dev,generator=gen)*2-1
            r=torch.rand(n,device=dev,generator=gen)*0.7+0.6
            cs.append(c);rs.append(r)
        pts=[]
        for k in range(3):
            th=torch.rand(n,2,device=dev,generator=gen)*6.2832
            Pk=cs[k].unsqueeze(1)+rs[k].unsqueeze(-1).unsqueeze(-1)*torch.stack([torch.cos(th),torch.sin(th)],-1)
            pts.append(Pk)  # (n,2,2) two points on circle k
        # transversal lines: connect point i of circle1 to point j of circle2 etc.
        # grid: lines A-C, A-D, B-C, B-D crossing circle3 etc — full scan too big; focus:
        # lines from circle1 points to circle2 points, second intersections with circle3; connector concyclicity
        A,Bb=pts[0][:,0],pts[0][:,1]
        C,D=pts[1][:,0],pts[1][:,1]
        c3,r3=cs[2],rs[2]
        res=[]
        for (P,Q) in [(A,C),(A,D),(Bb,C),(Bb,D)]:
            p1,p2,ok=cc_line2nd_batch(c3,r3,P,Q)
            res.append((p1,p2,ok))
        # connectors: join second intersections pairwise; test concyclicity of the 8 points subsets
        # simplest meaningful test: are 4 specific second-intersection points concyclic?
        # pick the "far" intersection heuristically — just test both sign combos aggregated
        cnt=0
        for combo in range(16):
            sel=[]
            bad=torch.zeros(n,dtype=torch.bool,device=dev)
            for k in range(4):
                pick=res[k][ (combo>>k)&1 ]
                okk=res[k][2]
                sel.append(pick);bad|=~okk
            P1,P2,P3,P4=sel
            # concyclic test via circle through P1,P2,P3 then distance to P4
            d21=P2-P1;d31=P3-P1
            M=torch.stack([torch.cat([d21,torch.ones(n,1,device=dev)],-1),torch.cat([d31,torch.ones(n,1,device=dev)],-1)],1)
            # circle x²+y²+fx+gy+h: solve linear leastsq-ish — use determinant test instead
            x=torch.stack([P1,P2,P3,P4],1)
            xx=(x*x).sum(-1)
            # determinant of [x y x²+y² 1] rows — concyclic iff 0
            Mdet=torch.stack([x[...,0],x[...,1],xx,torch.ones_like(xx)],-1)  # (n,4,4)
            detv=torch.linalg.det(Mdet)
            scale=(xx.abs().max(1).values+1)
            relz=(detv.abs()/scale**2<1e-9)&(~bad)
            cnt+=relz.sum().item()
        tot+=n
        if b%10==0: print(f'b {b} tot {tot} cnt {cnt} rate {tot/(time.time()-t0):.1f}',flush=True)
    print('DONE3C',tot,cnt,flush=True)
if __name__=='__main__':
    scan3c(nb=int(sys.argv[1]) if len(sys.argv)>1 else 40)
