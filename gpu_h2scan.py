import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
def gen_harm(n,seed):
    # harmonic quad: cyclic with AB*CD=BC*DA — parametrize by angles on circle: pick 4 angles, adjust? simpler: use tangent lengths hmm — known parametrization: vertices on unit circle at angles; harmonic iff products of opposite sides equal — rejection sample with correction is slow. Known construction: A,C arbitrary on circle; B on circle arbitrary; D chosen so AB*CD=BC*DA hmm — alternatively use the standard: harmonic quads are inversive images of squares hmm — simplest reliable: parameterize via symmetric angles: take angles t1,t2 and place A=e^{i t1}, B=e^{i t2}, C=e^{-i t1}*k hmm — not general.
    # Rejection-free method: sides proportional: in cyclic quad AB=2R sin(a/2) hmm — use arc parametrization: arcs a,b,c,d summing 2pi; sides 2R sin(arc/2); harmonic condition sin(a/2)sin(c/2)=sin(b/2)sin(d/2). Sample a,b,c then solve d=2pi-a-b-c — constraint rarely holds. Instead: sample a,b, then choose c and set d from constraint hmm — sin(a/2)sin(c/2)=sin(b/2)sin(d/2) with a+b+c+d=2pi — solve numerically per instance via Newton on c
    g=torch.Generator(device=dev).manual_seed(seed+31337)
    a=torch.rand(n,device=dev,generator=g)*2.0+0.5
    b=torch.rand(n,device=dev,generator=g)*2.0+0.5
    c=torch.rand(n,device=dev,generator=g)*2.0+0.5
    for it in range(60):
        d=2*torch.pi-a-b-c
        f=torch.sin(a/2)*torch.sin(c/2)-torch.sin(b/2)*torch.sin(d/2)
        # numeric jacobian in c hmm — df/dc = cos(c/2)sin(a/2)/2 + sin(b/2)cos(d/2)/2 (since dd/dc=-1, d sin(d/2)/dc = cos(d/2)/2 * -1 hmm careful)
        dfd=torch.cos(c/2)*torch.sin(a/2)/2+torch.sin(b/2)*torch.cos(d/2)/2
        c=torch.clamp(c-f/(dfd+1e-9),min=0.3,max=3.5)
        if torch.max(torch.abs(f))<1e-6:break
    d=2*torch.pi-a-b-c
    ok=(d>0.3)&(d<3.5)
    # angles on circle: cumulative arcs
    th0=torch.zeros(n,device=dev)
    th1=th0+a;th2=th1+b;th3=th2+c
    base=torch.rand(n,device=dev,generator=g)*6.28318
    A=torch.stack([torch.cos(th0+base),torch.sin(th0+base)],1)
    B=torch.stack([torch.cos(th1+base),torch.sin(th1+base)],1)
    C=torch.stack([torch.cos(th2+base),torch.sin(th2+base)],1)
    D=torch.stack([torch.cos(th3+base),torch.sin(th3+base)],1)
    sc=torch.rand(n,device=dev,generator=g)*0.6+0.7
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    def out(P):return P*sc[:,None]+tr
    return torch.stack([out(A),out(B),out(C),out(D)],1),ok
def angVX(P,X,v,o):
    V=P[:,v];O=P[:,o]
    d1=X-V;d2=O-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def dists(P,X):
    return torch.stack([torch.norm(X-P[:,i],dim=1) for i in range(4)],1)
def sides(P):
    return {(0,1):torch.norm(P[:,0]-P[:,1],dim=1),(1,2):torch.norm(P[:,1]-P[:,2],dim=1),(2,3):torch.norm(P[:,2]-P[:,3],dim=1),(3,0):torch.norm(P[:,3]-P[:,0],dim=1)}
def resid_sys(P,X,eq,rp,sp):
    r1=angVX(P,X,eq[0][0],eq[0][1])-angVX(P,X,eq[1][0],eq[1][1])
    dd=dists(P,X)
    ss=sides(P)
    r2=dd[:,rp[0]]/(dd[:,rp[1]]+1e-12)-ss[sp[0]]/(ss[sp[1]]+1e-12)
    return torch.stack([r1,r2],1)
def solve2(P,sys,iters=80):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid_sys(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid_sys(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid_sys(P,X,*sys)),dim=1).values<1e-3
    return X,conv
def inside_mask(P,X):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        Pi=P[:,i];Qi=P[:,(i+1)%4]
        cr=(Qi[:,0]-Pi[:,0])*(X[:,1]-Pi[:,1])-(Qi[:,1]-Pi[:,1])*(X[:,0]-Pi[:,0])
        s+=torch.sign(cr)
    return torch.abs(s)==4
def angXX(P,X,a,b):
    U=P[:,a]-X;W=P[:,b]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
# sanity: verify harmonic condition
P,ok=gen_harm(16,0)
ss=sides(P)
chk=(ss[(0,1)]*ss[(2,3)]-ss[(1,2)]*ss[(3,0)]).abs()
print('harmonic check',chk.max().item(),'ok frac',ok.float().mean().item(),flush=True)
# scan: X from angle+ratio system, conclusions: supplementary pairs + collinearities with circumcenter-intersection
eqs=[]
for v1 in range(4):
    for o1 in range(4):
        if o1==v1:continue
        for v2 in range(4):
            for o2 in range(4):
                if o2==v2:continue
                k=str(sorted([str((v1,o1)),str((v2,o2))]))
                if any(k==kk for kk,_ in eqs):continue
                eqs.append((k,((v1,o1),(v2,o2))))
eqs=[e for _,e in eqs]
ratios=[(i,j) for i in range(4) for j in range(4) if i<j]
sps=[((0,1),(2,3)),((1,2),(3,0)),((0,1),(1,2))]
hits=[]
t0=time.time()
n=256
for seed in range(5):
    P,okm0=gen_harm(n,seed*11+5)
    for eq in eqs:
        for rp in ratios:
            a1,a2=eq
            adj={(a1[0],a2[0]),(a2[0],a1[0])}
            if rp in adj:continue
            sp=sps[(seed+ratios.index(rp))%3]
            X,conv=solve2(P,(eq,rp,sp))
            okm=conv&inside_mask(P,X)
            if okm.sum()<n//3:continue
            Xv=X[okm];Pv=P[okm]
            s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
            s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
            fr1=(s1.abs()<2e-3).float().mean().item()
            fr2=(s2.abs()<2e-3).float().mean().item()
            if fr1>0.9 or fr2>0.9:
                hits.append((eq,rp,sp,fr1,fr2))
                print('HIT',eq,rp,sp,'%.2f %.2f'%(fr1,fr2),flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/h2scan.pkl','wb'))
print('total',len(hits),flush=True)
