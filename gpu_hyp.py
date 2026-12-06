import torch,numpy as np,time,sys,os
dev='cuda'
def lineX_t(p1,p2,p3,p4):
    d=p2-p1;e=p4-p3
    det=d[...,0]*(-e[...,1])-(-e[...,0])*d[...,1]
    det=torch.where(det.abs()<1e-20,torch.full_like(det,1e-20),det)
    t=((p3-p1)[...,0]*(-e[...,1])-(-e[...,0])*(p3-p1)[...,1])/det
    return p1+t.unsqueeze(-1)*d
def circum_t(p1,p2,p3):
    d=2*((p2-p1)[...,0]*(p3-p1)[...,1]-(p3-p1)[...,0]*(p2-p1)[...,1])
    d=torch.where(d.abs()<1e-20,torch.full_like(d,1e-20),d)
    s1=(p1*p1).sum(-1);s2=(p2*p2).sum(-1);s3=(p3*p3).sum(-1)
    ux=(s1*(p2[...,1]-p3[...,1])+s2*(p3[...,1]-p1[...,1])+s3*(p1[...,1]-p2[...,1]))/d
    uy=(s1*(p3[...,0]-p2[...,0])+s2*(p1[...,0]-p3[...,0])+s3*(p2[...,0]-p1[...,0]))/d
    return torch.stack([ux,uy],-1)
def orthoc(p1,p2,p3):
    # orthocenter = p1+p2+p3 - 2*circumcenter_offset... use vector formula H=A+B+C-2O? no: H = A+B+C - 2*O_proj... simpler: altitudes intersection
    # altitude from p1: perpendicular to p2p3
    d23=p3-p2;d13=p3-p1
    # line1: p1 + t*perp(d23); line2: p2 + s*perp(d13)
    def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
    return lineX_t(p1,p1+perp(d23),p2,p2+perp(d13))
def conic_rect_eval(pts4,q):
    # pts4: (n,4,2), q: (n,2). unique rectangular conic through pts4; return normalized eval at q
    x=pts4[...,0];y=pts4[...,1]
    # design rows: [x^2 - y^2, xy, x, y, 1] with rectangularity built in: A+C=0 -> use basis (x²-y²), xy, x, y, 1
    R=torch.stack([x*x-y*y,x*y,x,y,torch.ones_like(x)],-1)  # (n,4,5)
    # nullspace of (n,4,5): solve for coeffs — use svd
    U,S,Vh=torch.linalg.svd(R)
    c=Vh[...,-1,:]  # (n,5) last row — null vector
    qx=q[...,0];qy=q[...,1]
    val=c[...,0]*(qx*qx-qy*qy)+c[...,1]*qx*qy+c[...,2]*qx+c[...,3]*qy+c[...,4]
    # normalize by conic scale: use norm of coeffs and distance scale
    return val/ (torch.norm(c,dim=-1)+1e-30)
def objects_ncq(A,B,C,D):
    O={}
    O['A']=A;O['B']=B;O['C']=C;O['D']=D
    O['E']=lineX_t(A,B,C,D);O['F']=lineX_t(A,D,B,C);O['G']=lineX_t(A,C,B,D)
    # triangle circumcenters/orthocenters for the 4 triangles of the complete quadrilateral
    for nm,trip in [('ABC',(A,B,C)),('ABD',(A,B,D)),('ACD',(A,C,D)),('BCD',(B,C,D))]:
        O['o'+nm]=circum_t(*trip)
        O['h'+nm]=orthoc(*trip)
    # Miquel point: second intersection of circles (EAB)?? — use: M = second isct of circumcircles of triangles EAD hmm — classic: circles of 4 triangles concur. compute isct of circle ABC-circle ABD second point besides shared?? they share A,B — hmm — wrong pairs. Miquel of quad lines: triangles EBC hmm — skip exact miquel, use intersection of circles (FAB) hmm — approximate: M = lineX-free: second isct of circles through (E,A,D) and (F,A,B) hmm
    # simpler: add centroids and midpoints and ninepoint centers
    for nm,trip in [('ABC',(A,B,C)),('ABD',(A,B,D)),('ACD',(A,C,D)),('BCD',(B,C,D))]:
        O['c'+nm]=(trip[0]+trip[1]+trip[2])/3
    O['mAB']=(A+B)/2;O['mCD']=(C+D)/2;O['mAC']=(A+C)/2;O['mBD']=(B+D)/2;O['mAD']=(A+D)/2;O['mBC']=(B+C)/2
    O['mE']=(O['mAC']+O['mBD'])/2  # newton-ish
    return O
def scan_hyp(nbatch=2048,nb=100,seed0=0):
    from itertools import combinations
    torch.manual_seed(seed0)
    hits={}
    t0=time.time()
    for b in range(nb):
        pts=torch.rand(nbatch,4,2,device=dev)*2-1
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        O=objects_ncq(A,B,C,D)
        names=sorted(O.keys())
        P=torch.stack([O[k] for k in names],1)  # (n, K, 2)
        K=len(names)
        combos0=list(combinations(range(K),5))
        COLL=[{'A','B','E'},{'C','D','E'},{'A','D','F'},{'B','C','F'},{'A','C','G'},{'B','D','G'},
              {'A','B','mAB'},{'C','D','mCD'},{'A','C','mAC'},{'B','D','mBD'},{'A','D','mAD'},{'B','C','mBC'}]
        ORTH=[{'A','B','C','hABC'},{'A','B','D','hABD'},{'A','C','D','hACD'},{'B','C','D','hBCD'}]
        def okcomb(comb):
            ns={names[i] for i in comb}
            for cl in COLL:
                if len(ns&cl)>=3: return False
            for o_ in ORTH:
                if len(ns&o_)>=4: return False
            return True
        combos=[c for c in combos0 if okcomb(c)]
        # vectorized determinant form: 5 pts co-rect-hyperbolic iff det of 5x5 [x²-y²,xy,x,y,1] vanishes
        nc=len(combos)
        arr=torch.zeros(nbatch,nc,device=dev)
        for c0 in range(0,nc,64):
            ch=combos[c0:c0+64]
            cidx=torch.tensor(ch,device=dev)
            sel=P[:,cidx,:]
            x=sel[...,0];y=sel[...,1]
            M=torch.stack([x*x-y*y,x*y,x,y,torch.ones_like(x)],-1)
            rn=torch.norm(M,dim=-1,keepdim=True).clamp(min=1e-12)
            Mn=M/rn
            detv=torch.linalg.det(Mn)
            arr[:,c0:c0+64]=detv.abs()
            del sel,M,detv
        ex=(arr<1e-7).float().mean(0)  # exact-hit fraction per combo over this batch
        for ci in range(len(combos)):
            hits[ci]=hits.get(ci,0.0)+ex[ci].item()
        if b%20==0:
            print('b',b,'rate',nbatch/(time.time()-t0+1e-9),flush=True)
            rk=sorted(hits.items(),key=lambda kv:-kv[1])[:12]
            for ci,sc in rk: print('  partial frac',round(sc/(b+1),2),tuple(names[i] for i in combos[ci]),flush=True)
    print('HYPDONE')
    nb2=nb
    ranked=sorted(hits.items(),key=lambda kv:-kv[1])
    for ci,sc in ranked[:40]:
        print(f'frac {sc/nb2:.2f}', tuple(names[i] for i in combos[ci]))
if __name__=='__main__':
    scan_hyp()
