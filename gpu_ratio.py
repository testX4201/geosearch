# GPU scan: ratio-point constructions in cyclic quads (g22 vein at volume)
# E on AB (AE/AB=t), F on CD (DF/DC=s); scan incidence families among constructed objects
import torch, numpy as np, time, sys
dev='cuda'
torch.set_default_dtype(torch.float64)

def gen_cyc_t(seed,n):
    rng=np.random.RandomState(seed)
    out=[]
    while len(out)<n:
        arcs=np.sort(rng.rand(3)*3.6+0.7)
        a4=2*np.pi-arcs.sum()
        if a4<0.5: continue
        th=np.concatenate([[0],np.cumsum(np.concatenate([arcs,[a4]]))])[:-1]
        pts=np.stack([np.cos(th),np.sin(th)],-1)
        dd=min(np.linalg.norm(pts[i]-pts[(i+1)%4]) for i in range(4))
        if dd<0.5: continue
        out.append(pts)
    return torch.tensor(np.array(out),device=dev)

def lineX_t(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    den=d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0]
    ok=den.abs()>1e-11
    den=torch.where(ok,den,torch.full_like(den,1e-11))
    r=P3-P1
    t=(r[...,0]*d2[...,1]-r[...,1]*d2[...,0])/den
    return P1+t[...,None]*d1, ok

def circum_t(P1,P2,P3):
    m1=(P1+P2)/2;m2=(P1+P3)/2
    d1=P2-P1;d2=P3-P1
    a=d1[...,0];b=d1[...,1];c=d2[...,0];d=d2[...,1]
    e1=(m1*d1).sum(-1);e2=(m2*d2).sum(-1)
    det=a*d-b*c
    det=torch.where(det.abs()<1e-12,torch.full_like(det,1e-12),det)
    cx=(e1*d-b*e2)/det
    cy=(a*e2-e1*c)/det
    return torch.stack([cx,cy],-1)

def scan(seed=0,timebox=3300,logf='gpu_ratio_hits.log'):
    torch.manual_seed(seed)
    nq=5
    quads=gen_cyc_t(seed+999,nq)  # (G,4,2) unit circle
    G=quads.shape[0]
    flog=open(logf,'a')
    t0=time.time();nt=0;nh=0
    B=2048  # ratio-pair batch
    while time.time()-t0<timebox:
        # sample ratio pairs (t,s) in (0.08,0.92)
        ts=torch.rand(B,2,device=dev)*0.84+0.08
        # expand: (B,G,...)
        qb=quads[None,:,:,:].expand(B,G,4,2)
        A,Bb,C,D=qb[...,0,:],qb[...,1,:],qb[...,2,:],qb[...,3,:]
        t=ts[:,0].view(B,1,1);s=ts[:,1].view(B,1,1)
        E=A+(Bb-A)*t
        F=D+(C-D)*s  # DF/DC=s
        # E on AB, F on CD. line EF meets AD at S, BC at T
        S,_=lineX_t(E,F,A,D)
        T,_=lineX_t(E,F,Bb,C)
        P,_=lineX_t(A,Bb,C,D)  # AB x CD
        Q,_=lineX_t(A,D,Bb,C)  # AD x BC
        # circle tangency tests: (PEF) vs (QST) [g22gen shape], plus wiring variants
        def ccirc(P1,P2,P3):
            c=circum_t(P1,P2,P3)
            r=torch.sqrt(((P1-c)**2).sum(-1))
            return c,r
        tests={
         'PEF-QST':((P,E,F),(Q,S,T)),
         'PEF-QEF':((P,E,F),(Q,E,F)),
         'PST-QEF':((P,S,T),(Q,E,F)),
         'PEF-QAB':((P,E,F),(Q,A,Bb)),
         'PEF-QCD':((P,E,F),(Q,C,D)),
         'PES-QTF':((P,E,S),(Q,T,F)),
         'PEQ-FSQ':((P,E,Q),(F,S,Q)),
        }
        hits=torch.zeros(B,dtype=torch.bool,device=dev)
        for nm,((p1,p2,p3),(q1,q2,q3)) in tests.items():
            c1,r1=ccirc(p1,p2,p3)
            c2,r2=ccirc(q1,q2,q3)
            d=torch.sqrt(((c1-c2)**2).sum(-1))
            # tangent: d = r1+r2 or d=|r1-r2|
            dev=torch.minimum((d-(r1+r2)).abs(),(d-(r1-r2).abs()).abs())/(r1+r2)
            ex=(dev<1e-9)
            # require exact in >=3 instances and complementary-ratio structure excluded later
            nex=ex.sum(-1)  # over G
            hitpair= nex>=3
            if hitpair.any():
                for bi in torch.nonzero(hitpair).flatten().cpu().numpy()[:40]:
                    tv,sv=ts[bi,0].item(),ts[bi,1].item()
                    flog.write('RATIOHIT %s t=%.4f s=%.4f n=%d\n'%(nm,tv,sv,nex[bi].item()))
                    flog.flush()
                    nh+=1
                hits|=hitpair
        nt+=B
        if (nt//B)%8==0: print('ratio progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
    print('RATIODONE',nt,nh,flush=True)

if __name__=='__main__':
    scan(seed=int(sys.argv[1]) if len(sys.argv)>1 else 0)
