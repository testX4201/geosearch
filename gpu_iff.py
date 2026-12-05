# iff-scan: correlate incidence deviations across many random cyclic quads
# hypothesis: if dev_A small implies dev_B small across instances, "A iff B" candidate problem
import torch, numpy as np, time, sys
dev='cuda'
torch.set_default_dtype(torch.float64)

def lineX_t(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    den=d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0]
    den=torch.where(den.abs()<1e-12,torch.full_like(den,1e-12),den)
    r=P3-P1
    t=(r[...,0]*d2[...,1]-r[...,1]*d2[...,0])/den
    return P1+t[...,None]*d1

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

def gen_batch(n,seed):
    rng=np.random.RandomState(seed)
    out=[]
    while len(out)<n:
        m=min(n*2,4096)
        arcs=np.sort(rng.rand(m,3)*3.6+0.7,axis=1)
        a4=2*np.pi-arcs.sum(1)
        good=a4>0.5
        arcs=arcs[good];a4=a4[good]
        for i in range(len(arcs)):
            th=np.concatenate([[0],np.cumsum(np.concatenate([arcs[i],[a4[i]]]))])[:-1]
            pts=np.stack([np.cos(th),np.sin(th)],-1)
            dd=min(np.linalg.norm(pts[j]-pts[(j+1)%4]) for j in range(4))
            if dd<0.5: continue
            out.append(pts)
            if len(out)>=n: break
    return torch.tensor(np.array(out[:n]),device=dev)

def compute_devs(q):
    # q: (N,4,2) cyclic quads on unit circle. returns dict name -> (N,) deviation
    A,B,C,D=q[:,0],q[:,1],q[:,2],q[:,3]
    devs={}
    # metric relations on sides
    def ln(P1,P2): return torch.sqrt(((P1-P2)**2).sum(-1))
    AB,BC,CD,DA=ln(A,B),ln(B,C),ln(C,D),ln(D,A)
    AC,BD=ln(A,C),ln(B,D)
    devs['harmonic']=(AB*CD-BC*DA).abs()/(AB*CD+1e-9)
    devs['bicentric-ish']=(AB+CD-BC-DA).abs()
    devs['perpdiag']=torch.abs(((C-A)*(D-B)).sum(-1))/(AC*BD)
    devs['eqdiag']=(AC-BD).abs()
    # angle relations: cos-based deviations
    def cosat(U,V,W):
        d1=U-V;d2=W-V
        return (d1*d2).sum(-1)/torch.sqrt((d1*d1).sum(-1)*(d2*d2).sum(-1)).clamp(min=1e-12)
    # angle B = angle A + angle C style — use directed-ish proxies via cos of differences is hard; use tan half? simplify: compare angles via cos
    cosA=cosat(D,A,B);cosB=cosat(A,B,C);cosC=cosat(B,C,D);cosD=cosat(C,D,A)
    devs['B=2A-ish']=(cosB-(2*cosA**2-1)).abs()
    # isosceles trapezoid
    devs['isotrap']=(ln(A,D)-ln(B,C)).abs()+torch.abs(((D-A)*(C-B)).sum(-1))/(DA*BC+1e-9)*0
    # constructions
    P=lineX_t(A,B,C,D)
    Q=lineX_t(A,D,B,C)
    R=lineX_t(A,C,B,D)
    E=(A+B)/2;F=(C+D)/2  # midpoints AB,CD
    S=lineX_t(E,F,A,D)
    T=lineX_t(E,F,B,C)
    # tangency deviation of circles PEF, QST
    c1=circum_t(P,E,F);r1=torch.sqrt(((P-c1)**2).sum(-1))
    c2=circum_t(Q,S,T);r2=torch.sqrt(((Q-c2)**2).sum(-1))
    dd=torch.sqrt(((c1-c2)**2).sum(-1))
    devs['g22tang']=(torch.minimum((dd-(r1+r2)).abs(),(dd-(r1-r2).abs()).abs())/(r1+r2)).abs()
    # Miquel on PQ: U inverse of R — dev: is inverse point of R on line PQ?
    Rn=torch.sqrt((R*R).sum(-1))
    U=R/(Rn**2)[...,None]
    dPQ=Q-P
    devs['UonPQ']=torch.abs(dPQ[:,0]*(U[:,1]-P[:,1])-dPQ[:,1]*(U[:,0]-P[:,0]))/torch.sqrt((dPQ*dPQ).sum(-1)).clamp(min=1e-9)
    # orthocenter-ish: O on line? Gauss line: midpoints of diagonals+RQ collinear — always true, skip
    # Simson: foot deviations skip
    # angle bisector concurrence: bisectors of angle B and D meet on AC?
    return devs

def scan(seed=0,total=200000,timebox=3000):
    t0=time.time()
    alldev={}
    n=0
    while n<total and time.time()-t0<timebox:
        q=gen_batch(4096,seed+n)
        d=compute_devs(q)
        for k,v in d.items():
            alldev.setdefault(k,[]).append(v.cpu())
        n+=len(q)
    print('scanned',n,'quads')
    dd={k:torch.cat(v) for k,v in alldev.items()}
    names=list(dd)
    print('pairwise implication scan (smallness correlation):')
    # for each ordered pair (a,b): take quads with smallest 1% dev_a; compare mean dev_b vs baseline
    res=[]
    for a in names:
        da=dd[a]
        thresh=torch.quantile(da,0.01)
        sel=da<=thresh
        for b in names:
            if a==b: continue
            db=dd[b]
            ratio=(db[sel].mean()/db.mean()).item()
            res.append((ratio,a,b))
    res.sort()
    for ratio,a,b in res[:15]:
        print('%.3f  %s small => %s small'%(ratio,a,b))

if __name__=='__main__':
    scan(seed=int(sys.argv[1]) if len(sys.argv)>1 else 0)
