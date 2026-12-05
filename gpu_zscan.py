# trapezoid scan: AB parallel CD (trapezoid, non-cyclic generic), X-angle systems
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_mscan.py').read().split("print('metric-only scan")[0].replace("def resid2m","def _ur2m").replace("def solve2m","def _us2m"))
def gen_trap(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+999)
    # A,B on lower base; C,D on upper parallel line
    ax=torch.rand(n,device=dev,generator=g)*1.5
    bx=ax+torch.rand(n,device=dev,generator=g)*1.5+0.5
    h=torch.rand(n,device=dev,generator=g)*0.8+0.4
    dx=torch.rand(n,device=dev,generator=g)*1.5-0.2
    cx=dx+torch.rand(n,device=dev,generator=g)*1.5+0.4
    A=torch.stack([ax,torch.zeros_like(ax)],1)
    B=torch.stack([bx,torch.zeros_like(bx)],1)
    C=torch.stack([cx,h],1)
    D=torch.stack([dx,h],1)
    # random rotation+scale
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    ca=torch.cos(ang);sa=torch.sin(ang)
    sc=torch.rand(n,device=dev,generator=g)*0.6+0.7
    def rot(P):
        return torch.stack([(P[:,0]*ca-P[:,1]*sa)*sc[:,None].squeeze(1),(P[:,0]*sa+P[:,1]*ca)*sc[:,None].squeeze(1)],1)
    return torch.stack([rot(A),rot(B),rot(C),rot(D)],1)
def angVX(P,X,v,o):
    U=P[:,o]-X;W=P[:,v]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def resid_z(P,X,eq1,rp,sp):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    dd=dists(P,X)
    ss=sides(P)
    r2=dd[:,rp[0]]/(dd[:,rp[1]]+1e-12)-ss[sp[0]]/(ss[sp[1]]+1e-12)
    return torch.stack([r1,r2],1)
def solvez(P,sys,iters=80):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid_z(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid_z(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid_z(P,X,*sys)),dim=1).values<1e-3
    return X,conv
def angXX(P,X,a,b):
    U=P[:,a]-X;W=P[:,b]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('trapezoid scan',flush=True)
eqs=[]
for v1 in range(4):
    for o1 in range(4):
        if o1==v1:continue
        for v2 in range(4):
            for o2 in range(4):
                if o2==v2 or v2==v1:continue
                eqs.append(((v1,o1),(v2,o2)))
eqs=eqs[::7]
rps=[(i,j) for i in range(4) for j in range(4) if i<j]
sps=[((0,1),(2,3)),((1,2),(3,0))]
hits=[]
t0=time.time()
n=256
for seed in range(3):
    P=gen_trap(n,seed*7+2)
    for eq in eqs:
        for rp in rps:
            for sp in sps:
                X,conv=solvez(P,(eq,rp,sp))
                okm=conv&inside_mask(P,X)
                if okm.sum()<n//3:continue
                Xv=X[okm];Pv=P[okm]
                s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
                s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
                p1=(angXX(Pv,Xv,0,1)-1.5707963).abs()<2e-3
                fr1=(s1.abs()<2e-3).float().mean().item()
                fr2=(s2.abs()<2e-3).float().mean().item()
                frp=p1.float().mean().item()
                if max(fr1,fr2,frp)>0.9:
                    hits.append((eq,rp,sp,fr1,fr2,frp))
                    print('HIT',eq,rp,'%.2f %.2f %.2f'%(fr1,fr2,frp),flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/zscan.pkl','wb'))
print('total',len(hits),flush=True)
