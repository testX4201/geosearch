import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
def fuss_R(d,r):
    lo=d+1e-5;hi=d+12.0
    for _ in range(60):
        mid=(lo+hi)/2
        f=1/(mid+d)**2+1/(mid-d)**2-1/r**2
        mask=f>0
        lo=torch.where(mask,mid,lo);hi=torch.where(mask,hi,mid)
    return (lo+hi)/2
def gen_bic(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+911)
    d=torch.rand(n,device=dev,generator=g)*0.3+0.08
    r=torch.ones(n,device=dev)
    phi=torch.rand(n,device=dev,generator=g)*6.28318
    R=fuss_R(d,r)
    cx=torch.stack([d,torch.zeros(n,device=dev)],1)
    P=cx+R[:,None]*torch.stack([torch.cos(phi),torch.sin(phi)],1)
    verts=[P.clone()]
    ok=torch.ones(n,dtype=torch.bool,device=dev)
    for i in range(3):
        L=torch.norm(P,dim=1)
        base=torch.atan2(P[:,1],P[:,0])
        alpha=torch.acos(torch.clamp(1/L,-1,1))
        tang=base+alpha
        T=torch.stack([torch.cos(tang),torch.sin(tang)],1)
        dirv=T-P
        dirv=dirv/(torch.norm(dirv,dim=1,keepdim=True)+1e-12)
        oc=P-cx
        b=2*(oc*dirv).sum(1)
        c=(oc*oc).sum(1)-R*R
        disc=b*b-4*c
        sq=torch.sqrt(torch.clamp(disc,min=1e-12))
        t1=(-b+sq)/2;t2=(-b-sq)/2
        t=torch.where(torch.abs(t1)>1e-7,t1,t2)
        P=P+t[:,None]*dirv
        verts.append(P.clone())
    # random rotation+scale for variety
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    ca=torch.cos(ang);sa=torch.sin(ang)
    sc=torch.rand(n,device=dev,generator=g)*0.8+0.6
    out=[]
    for V in verts:
        rot=torch.stack([ca*V[:,0]-sa*V[:,1],sa*V[:,0]+ca*V[:,1]],1)*sc[:,None]
        out.append(rot)
    return torch.stack(out,1)
def angVX(P,X,v,o):
    V=P[:,v];O=P[:,o]
    d1=X-V;d2=O-V
    n1=torch.norm(d1,dim=1);n2=torch.norm(d2,dim=1)
    cosv=(d1*d2).sum(1)/(n1*n2+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def dists(P,X):
    return torch.stack([torch.norm(X-P[:,i],dim=1) for i in range(4)],1)
def sides(P):
    return {(0,1):torch.norm(P[:,0]-P[:,1],dim=1),(1,2):torch.norm(P[:,1]-P[:,2],dim=1),(2,3):torch.norm(P[:,2]-P[:,3],dim=1),(3,0):torch.norm(P[:,3]-P[:,0],dim=1)}
print('gen test',flush=True)
P=gen_bic(8,1)
print('shape',P.shape,flush=True)
# verify tangential: sums of opposite sides equal
ss=sides(P)
print('pitot check',(ss[(0,1)]+ss[(2,3)]-ss[(1,2)]-ss[(3,0)]).abs().max().item(),flush=True)
# verify cyclic: opposite angles supplementary — compute angle ABC + CDA
def vangle(P,a,b,c):
    U=P[:,a]-P[:,b];W=P[:,c]-P[:,b]
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
s=vangle(P,0,1,2)+vangle(P,2,3,0)-3.14159265
print('cyclic check',s.abs().max().item(),flush=True)

def resid_sys(P,X,sys):
    (e1,e2),rp,sidepair=sys
    v1,w1=e1;v2,w2=e2
    r1=angVX(P,X,v1,w1)-angVX(P,X,v2,w2)
    dd=dists(P,X)
    ss=sides(P)
    tgt=ss[sidepair[0]]/(ss[sidepair[1]]+1e-12)
    r2=dd[:,rp[0]]/(dd[:,rp[1]]+1e-12)-tgt
    return torch.stack([r1,r2],1)
def solve_mixed(P,sys,iters=90):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid_sys(P,X,sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            r2=resid_sys(P,X+e,sys)
            J[:,:,j]=(r2-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    return X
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
eqs=[]
for v1 in range(4):
    for o1 in range(4):
        if o1==v1:continue
        for v2 in range(4):
            for o2 in range(4):
                if o2==v2:continue
                eqs.append(((v1,o1),(v2,o2)))
seen=set();ue=[]
for e in eqs:
    k=str(sorted([str(e[0]),str(e[1])]))
    if k in seen:continue
    seen.add(k);ue.append(e)
eqs=ue
ratios=[(i,j) for i in range(4) for j in range(4) if i<j]
spairs=[((0,1),(2,3)),((1,2),(3,0)),((0,1),(1,2)),((2,3),(3,0))]
print('scan start eqs',len(eqs),flush=True)
hits=[]
t0=time.time()
n=256
import itertools
for seed in range(6):
    P=gen_bic(n,seed*13+2)
    ss=sides(P)
    for eq in eqs:
        for rp in ratios:
            a1,a2=eq
            adj={(a1[0],a2[0]),(a2[0],a1[0])}
            if rp in adj:continue
            sp=spairs[(seed+ratios.index(rp))%4]
            sys=(eq,rp,sp)
            X=solve_mixed(P,sys)
            r=resid_sys(P,X,sys)
            conv=torch.max(torch.abs(r),dim=1).values<1e-3
            okm=conv&inside_mask(P,X)
            if okm.sum()<n//3:continue
            Xv=X[okm];Pv=P[okm]
            s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
            s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
            fr1=(s1.abs()<2e-3).float().mean().item()
            fr2=(s2.abs()<2e-3).float().mean().item()
            if fr1>0.85 or fr2>0.85:
                hits.append((eq,rp,sp,fr1,fr2))
                print('HIT',eq,rp,sp,'%.2f %.2f'%(fr1,fr2),flush=True)
    print('seed',seed,'done',time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/bicscan.pkl','wb'))
print('total hits',len(hits),flush=True)
