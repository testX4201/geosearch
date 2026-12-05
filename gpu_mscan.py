import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
def gen_cyc(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+777)
    th=torch.rand(n,4,device=dev,generator=g)*6.28318
    th,_=torch.sort(th,dim=1)
    base=torch.rand(n,device=dev,generator=g)*6.28318
    sc=torch.rand(n,device=dev,generator=g)*0.6+0.7
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    pts=[]
    for i in range(4):
        ang=th[:,i]+base
        pts.append(torch.stack([torch.cos(ang),torch.sin(ang)],1)*sc[:,None]+tr)
    return torch.stack(pts,1)
def dists(P,X):
    return torch.stack([torch.norm(X-P[:,i],dim=1) for i in range(4)],1)
def sides(P):
    return {(0,1):torch.norm(P[:,0]-P[:,1],dim=1),(1,2):torch.norm(P[:,1]-P[:,2],dim=1),(2,3):torch.norm(P[:,2]-P[:,3],dim=1),(3,0):torch.norm(P[:,3]-P[:,0],dim=1)}
def resid2m(P,X,rpair1,rpair2,sp):
    dd=dists(P,X)
    ss=sides(P)
    r1=dd[:,rpair1[0]]/(dd[:,rpair1[1]]+1e-12)-ss[(sp[0],sp[1])]/(ss[(sp[2],sp[3])]+1e-12)
    r2=dd[:,rpair2[0]]/(dd[:,rpair2[1]]+1e-12)-ss[(sp[2],sp[3])]/(ss[(sp[0],sp[1])]+1e-12)
    return torch.stack([r1,r2],1)
def solve2m(P,sys,iters=90):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid2m(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid2m(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid2m(P,X,*sys)),dim=1).values<1e-3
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
print('metric-only scan: X defined by TWO ratio constraints, test angle conclusions',flush=True)
rpairs=[(i,j) for i in range(4) for j in range(4) if i<j]
sps4=[(0,1,2,3),(1,2,3,0),(0,1,1,2),(2,3,3,0)]
hits=[]
t0=time.time()
n=256
import itertools
for seed in range(5):
    P=gen_cyc(n,seed*17+3)
    for r1 in rpairs:
        for r2 in rpairs:
            if r1==r2:continue
            if len(set(r1+r2))<3:continue
            for sp in sps4:
                sys=(r1,r2,sp)
                X,conv=solve2m(P,sys)
                okm=conv&inside_mask(P,X)
                if okm.sum()<n//3:continue
                Xv=X[okm];Pv=P[okm]
                s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
                s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
                fr1=(s1.abs()<2e-3).float().mean().item()
                fr2=(s2.abs()<2e-3).float().mean().item()
                if fr1>0.9 or fr2>0.9:
                    hits.append((r1,r2,sp,fr1,fr2))
                    print('HIT',r1,r2,sp,'%.2f %.2f'%(fr1,fr2),flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/mscan.pkl','wb'))
print('total',len(hits),flush=True)
