# xy2: disjoint-constraint system pairs + mixed angle/ratio systems, harmonic family
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def angXX(P,X,a,b):
    U=P[:,a]-X;W=P[:,b]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def distsP(P,X):
    return torch.stack([torch.norm(X-P[:,i],dim=1) for i in range(4)],1)
def sidesP(P):
    return {(0,1):torch.norm(P[:,0]-P[:,1],dim=1),(1,2):torch.norm(P[:,1]-P[:,2],dim=1),(2,3):torch.norm(P[:,2]-P[:,3],dim=1),(3,0):torch.norm(P[:,3]-P[:,0],dim=1)}
# system types: ('aa',eq1,eq2) double-angle or ('ar',eq,rp,sp) angle+ratio
def residS(P,X,sys):
    if sys[0]=='aa':
        eq1,eq2=sys[1],sys[2]
        r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
        r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
    else:
        eq,rp,sp=sys[1],sys[2],sys[3]
        r1=angVX(P,X,eq[0][0],eq[0][1])-angVX(P,X,eq[1][0],eq[1][1])
        dd=distsP(P,X);ss=sidesP(P)
        r2=dd[:,rp[0]]/(dd[:,rp[1]]+1e-12)-ss[sp[0]]/(ss[sp[1]]+1e-12)
    return torch.stack([r1,r2],1)
def solveS(P,sys,iters=80):
    X=P.mean(1).clone()
    for it in range(iters):
        r=residS(P,X,sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(residS(P,X+e,sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(residS(P,X,sys)),dim=1).values<1e-3
    return X,conv
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('xy2 disjoint scan',flush=True)
# disjoint double-angle systems: constraints involve distinct vertex sets
SYS=[
 ('aa',((1,0),(0,3)),((3,2),(1,0))),   # uses B,A,D,C hmm — vertices B,A,D,C all hmm
 ('aa',((0,1),(1,2)),((2,3),(0,1))),   # A,B,C,D hmm
 ('aa',((2,3),(3,0)),((0,1),(2,3))),
 ('ar',((1,0),(0,3)),(0,2),((0,1),(2,3))),  # angle + ratio XA/XC = AB/CD hmm
 ('ar',((3,2),(2,1)),(1,3),((1,2),(3,0))),
]
n=256
hits=[]
t0=time.time()
for seed in range(3):
    P,okm0=gen_harm(n,seed*11+5)
    sols=[]
    for sys in SYS:
        X,conv=solveS(P,sys)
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
pickle.dump(hits,open('/tmp/xy2.pkl','wb'))
print('total',len(hits),flush=True)
