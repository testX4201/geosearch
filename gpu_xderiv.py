import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
def gen_od(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed)
    a=torch.rand(n,device=dev,generator=g)*0.8+0.2
    c=torch.rand(n,device=dev,generator=g)*0.8+0.2
    b=torch.rand(n,device=dev,generator=g)*0.8+0.2
    d=torch.rand(n,device=dev,generator=g)*0.8+0.2
    A=torch.stack([a,torch.zeros(n,device=dev)],1)
    C=torch.stack([-c,torch.zeros(n,device=dev)],1)
    B=torch.stack([torch.zeros(n,device=dev),b],1)
    D=torch.stack([torch.zeros(n,device=dev),-d],1)
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    ca=torch.cos(ang);sa=torch.sin(ang)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],1)+tr
    return torch.stack([rot(A),rot(B),rot(C),rot(D)],1)
def angVX(P,X,v,o):
    V=P[:,v];O=P[:,o]
    d1=X-V;d2=O-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def dists(P,X):
    return torch.stack([torch.norm(X-P[:,i],dim=1) for i in range(4)],1)
def sides(P):
    return {(0,1):torch.norm(P[:,0]-P[:,1],dim=1),(1,2):torch.norm(P[:,1]-P[:,2],dim=1),(2,3):torch.norm(P[:,2]-P[:,3],dim=1),(3,0):torch.norm(P[:,3]-P[:,0],dim=1)}
def solve_sys(P,eq,rp,sp,iters=90):
    (e1,e2)=eq
    X=P.mean(1).clone()
    def resid(Xx):
        r1=angVX(P,Xx,e1[0],e1[1])-angVX(P,Xx,e2[0],e2[1])
        dd=dists(P,Xx)
        ss=sides(P)
        r2=dd[:,rp[0]]/(dd[:,rp[1]]+1e-12)-ss[sp[0]]/(ss[sp[1]]+1e-12)
        return torch.stack([r1,r2],1)
    for it in range(iters):
        r=resid(X)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid(X+e)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid(X)),dim=1).values<1e-3
    return X,conv
def inside_mask(P,X):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        Pi=P[:,i];Qi=P[:,(i+1)%4]
        cr=(Qi[:,0]-Pi[:,0])*(X[:,1]-Pi[:,1])-(Qi[:,1]-Pi[:,1])*(X[:,0]-Pi[:,0])
        s+=torch.sign(cr)
    return torch.abs(s)==4
def intersection(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    den=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    den=torch.where(torch.abs(den)<1e-12,torch.full_like(den,1e-12),den)
    tt=((P3[:,0]-P1[:,0])*d2[:,1]-(P3[:,1]-P1[:,1])*d2[:,0])/den
    return P1+tt[:,None]*d1
print('XDERIV scan: X from constraint system, Y = classical construct from X, scan incidences',flush=True)
# systems known exact on some branch: SYS3-style: angle(XAC)=angle(XBD)+XA/XC
eqs=[((0,2),(1,3)),((0,1),(3,2))]
ratios=[(0,2),(0,1)]
sps=[((0,1),(2,3)),((1,2),(3,0))]
hits=[]
t0=time.time()
n=256
for seed in range(5):
    P=gen_od(n,seed*7+101)
    for eq in eqs:
        for rp in ratios:
            for sp in sps:
                X,conv=solve_sys(P,eq,rp,sp)
                okm=conv&inside_mask(P,X)
                if okm.sum()<n//3:continue
                Xv=X[okm];Pv=P[okm]
                # E = diagonal intersection
                E=intersection(Pv[:,0],Pv[:,2],Pv[:,1],Pv[:,3])
                # derived points: reflection of X in AC-line direction hmm — reflect across diagonal lines
                # Y1 = reflection of X across line AC
                d=Pv[:,2]-Pv[:,0];d=d/(torch.norm(d,dim=1,keepdim=True)+1e-12)
                rel=Xv-Pv[:,0]
                proj=(rel*d).sum(1,keepdim=True)*d
                Y1=Pv[:,0]+2*proj-rel
                # Y2 = intersection of line XE with circumcircle hmm — with line BD hmm instead: intersection of line through X perp to XE hmm — simpler: Y2 = second intersection of line X-E with hmm — use line XE meet side AB hmm — do: intersections of line XE with the four sidelines, pick foot on line hmm — simpler test: incidences of X,Y1,E themselves
                best=[]
                def colltest(P1,P2,P3,tag):
                    v1=P2-P1;v2=P3-P1
                    cr=torch.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])/(torch.norm(v1,dim=1)*torch.norm(v2,dim=1)+1e-9)
                    if torch.max(cr)<2e-3:best.append((tag,float(torch.max(cr))))
                for vi,vnm in enumerate('ABCD'):
                    colltest(Xv,Y1,Pv[:,vi],'X-reflX-'+vnm)
                colltest(Xv,E,Y1,'X-E-reflX')
                # midpoint of X,Y1 on AC trivially — skip
                # test: reflectX collinear with B,D (the other diagonal)
                colltest(Y1,Pv[:,1],Pv[:,3],'reflX-on-BD')
                colltest(Xv,Pv[:,1],Pv[:,3],'X-on-BD')
                colltest(Xv,Pv[:,0],Pv[:,2],'X-on-AC')
                if best:
                    hits.append((eq,rp,sp,best))
                    print('HIT',eq,rp,sp,best,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/xderiv.pkl','wb'))
print('total',len(hits),flush=True)
