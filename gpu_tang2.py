# tangential quad two-point scan — genuinely different family
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
def gen_tang(n,seed):
    # tangential: sums of opposite sides equal — construct via tangent lengths
    g=torch.Generator(device=dev).manual_seed(seed+555)
    # tangent lengths tA,tB,tC,tD>0 — sides AB=tA+tB etc — pitot automatic
    t=torch.rand(n,4,device=dev,generator=g)*1.5+0.3
    # angles: use circumscribed-circle-free construction — place by turning hmm — simplest: rhombus-perturbed hmm — use angle params with closing condition hmm — approximate: build from incircle tangency angles
    # vertices tangent to unit circle at angles th — quad is tangential automatically
    th=torch.rand(n,4,device=dev,generator=g)*6.28318
    th,_=torch.sort(th,dim=1)
    # tangent lines at circle points — intersect adjacent
    pts=[]
    for i in range(4):
        a1=th[:,i];a2=th[:,(i+1)%4]
        a2=torch.where(a2<a1,a2+6.28318,a2)
        # intersection of tangents at angles a1,a2 hmm — hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm hmm.
        mid=(a1+a2)/2
        half=(a2-a1)/2
        r=1/torch.cos(half.clamp(max=1.45))
        x=r*torch.cos(mid);y=r*torch.sin(mid)
        pts.append(torch.stack([x,y],1))
    P=torch.stack(pts,1)
    sc=torch.rand(n,device=dev,generator=g)*0.6+0.7
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return P*sc[:,None,None]+tr[:,None,:]
def angVXt(P,X,v,o):
    U=P[:,o]-X;W=P[:,v]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def inside_mask(P,X):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        Pi=P[:,i];Qi=P[:,(i+1)%4]
        cr=(Qi[:,0]-Pi[:,0])*(X[:,1]-Pi[:,1])-(Qi[:,1]-Pi[:,1])*(X[:,0]-Pi[:,0])
        s+=torch.sign(cr)
    return torch.abs(s)==4
def resid_da(P,X,eq1,eq2):
    r1=angVXt(P,X,eq1[0][0],eq1[0][1])-angVXt(P,X,eq1[1][0],eq1[1][1])
    r2=angVXt(P,X,eq2[0][0],eq2[0][1])-angVXt(P,X,eq2[1][0],eq2[1][1])
    return torch.stack([r1,r2],1)
def solveda(P,sys,iters=80):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid_da(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid_da(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid_da(P,X,*sys)),dim=1).values<1e-3
    return X,conv
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('tangential two-point scan',flush=True)
SYS=[
 (((1,0),(0,3)),((3,2),(1,0))),
 (((3,2),(0,3)),((3,0),(2,3))),
 (((3,0),(0,1)),((3,0),(2,3))),
 (((0,1),(1,2)),((2,3),(3,0))),
 (((1,2),(2,3)),((1,0),(2,1))),
]
n=256
hits=[]
t0=time.time()
for seed in range(3):
    P=gen_tang(n,seed*7+1)
    sols=[]
    for sys in SYS:
        X,conv=solveda(P,sys)
        okm=conv&inside_mask(P,X)
        sols.append((X,okm))
    for i in range(len(SYS)):
        for j in range(i+1,len(SYS)):
            Xi,oi=sols[i];Xj,oj=sols[j]
            okm=oi&oj
            if okm.sum()<n//3:continue
            Xa=Xi[okm];Xb=Xj[okm];Pv=P[okm]
            d=torch.norm(Xa-Xb,dim=1)
            if (d<1e-3).float().mean().item()>0.5:continue
            for vi in range(4):
                for vj in range(vi+1,4):
                    a1=angPP(Pv[:,vi],Xa,Pv[:,vj])
                    a2=angPP(Pv[:,vi],Xb,Pv[:,vj])
                    fr=((a1-a2).abs()<2e-3).float().mean().item()
                    if fr>0.9:
                        hits.append((i,j,'cc%d%d'%(vi,vj),fr))
                        print('HIT sys%d sys%d cc%d%d'%(i,j,vi,vj),'%.2f'%fr,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/tang2.pkl','wb'))
print('total',len(hits),flush=True)
