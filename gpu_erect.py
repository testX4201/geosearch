# erected-similar-triangle scan in cyclic quads: apex incidences vs rotation angle theta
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

def rot(v,cos,sin):
    x,y=v[...,0],v[...,1]
    return torch.stack([x*cos-y*sin,x*sin+y*cos],-1)

def scan(seed=0,timebox=3300,logf='gpu_erect_hits.log'):
    torch.manual_seed(seed)
    nq=5
    quads=gen_cyc_t(seed+999,nq)
    G=quads.shape[0]
    flog=open(logf,'a')
    t0=time.time();nt=0;nh=0
    # theta grid: apex angle parameter — erect similar triangles on sides with base angle theta
    B=64  # theta batch
    while time.time()-t0<timebox:
        theta=torch.rand(B,device=dev)*np.pi/2+0.05  # base angle in (0,pi/2)
        # outward normals — erect externally: rotate side direction by theta scaled
        # apex = midpoint + perpendicular height = (len/2)*tan(theta) outward
        qb=quads[None,:,:,:].expand(B,G,4,2)
        apices=[]
        for i in range(4):
            P1=qb[...,i,:];P2=qb[...,(i+1)%4,:]
            mid=(P1+P2)/2
            d=P2-P1
            L=torch.sqrt((d*d).sum(-1,keepdim=True))
            perp=torch.stack([-d[...,1],d[...,0]],-1)/L.clamp(min=1e-12)
            # outward = away from circumcenter origin
            sgn=torch.sign((mid*perp).sum(-1,keepdim=True))
            sgn=torch.where(sgn==0,torch.ones_like(sgn),sgn)
            h=(L/2)*torch.tan(theta).view(B,1,1)
            ap=mid+perp*sgn*h
            apices.append(ap)
        A0,A1,A2,A3=apices
        # incidence battery among apices and quad objects
        A,Bb,C,D=qb[...,0,:],qb[...,1,:],qb[...,2,:],qb[...,3,:]
        R=lineX_t(A,C,Bb,D)
        P=lineX_t(A,Bb,C,D)
        Q=lineX_t(A,D,Bb,C)
        tests={}
        # opposite apex lines concurrent with diagonals intersection R?
        X02=lineX_t(A0,A2,A1,A3)  # intersection of apex lines 02 and 13
        # 1. apex-quad intersection X02 collinear with R and O(=origin)?
        O=torch.zeros_like(R)
        d=X02-R
        tests['X02-R-O']=torch.abs(d[...,0]*(O[...,1]-R[...,1])-d[...,1]*(O[...,0]-R[...,0]))/torch.sqrt((d*d).sum(-1)).clamp(min=1e-9)
        # 2. apex lines A0A2, A1A3 perpendicular?
        d1=A2-A0;d2=A3-A1
        tests['apexlines-perp']=torch.abs((d1*d2).sum(-1))/torch.sqrt((d1*d1).sum(-1)*(d2*d2).sum(-1)).clamp(min=1e-9)
        # 3. apex quadrilateral cyclic? dev = |capex circle equalization|
        c=circum_t(A0,A1,A2)
        r=torch.sqrt(((A0-c)**2).sum(-1))
        tests['apexquad-cyclic']=(torch.sqrt(((A3-c)**2).sum(-1))-r).abs()/(r+1e-9)
        # 4. X02 collinear with P,Q?
        dpq=Q-P
        tests['X02-on-PQ']=torch.abs(dpq[...,0]*(X02[...,1]-P[...,1])-dpq[...,1]*(X02[...,0]-P[...,0]))/torch.sqrt((dpq*dpq).sum(-1)).clamp(min=1e-9)
        # 5. midpoints of opposite apex segments collinear with diagonal midpoints (Gauss-ish)
        m02=(A0+A2)/2;m13=(A1+A3)/2
        dmm=m13-m02
        mad=(A+C)/2
        tests['apexmid-line-thru-diagmid']=torch.abs(dmm[...,0]*(mad[...,1]-m02[...,1])-dmm[...,1]*(mad[...,0]-m02[...,0]))/torch.sqrt((dmm*dmm).sum(-1)).clamp(min=1e-9)
        for nm,devv in tests.items():
            # exact across ALL G instances (universal in theta means all thetas exact — count)
            ex=(devv<1e-9).sum(-1)  # over G
            hitb=(ex>=3)
            if hitb.any():
                for bi in torch.nonzero(hitb).flatten().cpu().numpy()[:10]:
                    flog.write('ERECTHIT %s theta=%.4f n=%d\n'%(nm,theta[bi].item(),ex[bi].item()))
                    flog.flush()
                    nh+=1
        nt+=B
        if (nt//B)%40==0: print('erect progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
    print('ERECTDONE',nt,nh,flush=True)

if __name__=='__main__':
    scan(seed=int(sys.argv[1]) if len(sys.argv)>1 else 0)
