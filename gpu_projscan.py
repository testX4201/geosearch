import torch,time
dev='cuda'
# G3 projective scan: random convex quads, X random interior, cevians from vertices through X meet opposite sides/diagonals; test collinearities + concyclicities of generated points in special families (orthodiagonal, harmonic-cyclic) vs general baseline.
torch.manual_seed(0)
def gen_od(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+300)
    d=torch.rand(n,4,device=dev,generator=g)*0.8+0.2
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    A=torch.stack([d[:,0],torch.zeros(n,device=dev)],-1)
    C=torch.stack([-d[:,2],torch.zeros(n,device=dev)],-1)
    B=torch.stack([torch.zeros(n,device=dev),d[:,1]],-1)
    D=torch.stack([torch.zeros(n,device=dev),-d[:,3]],-1)
    ca=torch.cos(ang);sa=torch.sin(ang)
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],-1)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return torch.stack([rot(A)+tr,rot(B)+tr,rot(C)+tr,rot(D)+tr],1)
def gen_rand(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+900)
    pts=torch.rand(n,4,2,device=dev,generator=g)*0.8+0.1
    return pts
def intersect_lines(P1,P2,P3,P4):
    # line P1P2 x line P3P4 batched
    d1=P2-P1;d2=P4-P3
    denom=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    denom=torch.where(torch.abs(denom)<1e-12,torch.full_like(denom,1e-12),denom)
    t=((P3[:,0]-P1[:,0])*d2[:,1]-(P3[:,1]-P1[:,1])*d2[:,0])/denom
    return P1+t.unsqueeze(-1)*d1
def collinear(P,Q,R):
    v1=Q-P;v2=R-P
    return (v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0]).abs()
def concyclic4(P,Q,R,S):
    # test if 4 points concyclic via perpendicular bisector consistency — use determinant method
    x1,y1=P[:,0],P[:,1];x2,y2=Q[:,0],Q[:,1];x3,y3=R[:,0],R[:,1];x4,y4=S[:,0],S[:,1]
    def rows(x,y):
        return torch.stack([x*x+y*y,x,y,torch.ones_like(x)],-1)
    M=torch.stack([rows(x1,y1),rows(x2,y2),rows(x3,y3),rows(x4,y4)],1)  # n,4,4
    return torch.det(M).abs()
def scale_of(pts):
    return (pts[:,:,0].max(1).values-pts[:,:,0].min(1).values).clamp(min=1e-6)
results=[]
t0=time.time()
for fam_name,gen in [('orthodiag',gen_od),('generic',gen_rand)]:
    for seed in range(60):
        P=gen(2048,seed*13+1)
        A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
        n=P.shape[0]
        sc=scale_of(P)
        # X interior: weighted centroid jitter
        g2=torch.Generator(device=dev).manual_seed(seed*13+77)
        w=torch.rand(n,4,device=dev,generator=g2)
        w=w/w.sum(1,keepdim=True)
        X=(w.unsqueeze(-1)*P).sum(1)
        # cevian intersections: line AX meets CD at E1 hmm — use lines through X from each vertex to opposite SIDE
        E_AB=intersect_lines(A,X,C,D)  # AX meets CD
        E_BC=intersect_lines(B,X,D,A)  # BX meets DA
        E_CD=intersect_lines(C,X,A,B)  # CX meets AB
        E_DA=intersect_lines(D,X,B,C)  # DX meets BC
        # diagonal intersection point P0
        P0=intersect_lines(A,C,B,D)
        # test collinearities among generated triples + X + P0 + vertices
        pts={'X':X,'P0':P0,'E_AB':E_AB,'E_BC':E_BC,'E_CD':E_CD,'E_DA':E_DA}
        keys=list(pts)
        hits=[]
        for i in range(len(keys)):
            for j in range(i+1,len(keys)):
                for k in range(j+1,len(keys)):
                    cl=collinear(pts[keys[i]],pts[keys[j]],pts[keys[k]])/sc
                    frac=(cl<1e-3).float().mean().item()
                    if frac>0.05:
                        hits.append(('coll',keys[i],keys[j],keys[k],round(frac,3)))
        # concyclicity of X,E-quads with vertices hmm — test a few natural ones
        for quad_pts,name in [((E_AB,E_BC,E_CD,E_DA),'Equad'),((X,E_AB,E_CD,A),'X-EAB-ECD-A'),((X,E_BC,E_DA,B),'x2')]:
            cc=concyclic4(*quad_pts)/(sc**3)
            frac=(cc<1e-3).float().mean().item()
            if frac>0.05:
                hits.append(('concyc',name,round(frac,3)))
        if hits:
            results.append((fam_name,seed,hits))
print('time',time.time()-t0)
seen=set()
for fam,seed,hits in results:
    for h in hits:
        key=(fam,h[0],)+tuple(sorted(str(x) for x in h[1:-1]))
        if key in seen:continue
        seen.add(key)
        print(fam,h)
