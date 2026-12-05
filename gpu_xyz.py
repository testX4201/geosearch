# three-point joint scan: triples of points from different systems concyc with vertex pair
import torch, pickle, time, itertools
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def resid_da(P,X,eq1,eq2):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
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
print('xyz scan',flush=True)
SYS=[
 (((1,0),(0,3)),((3,2),(1,0))),
 (((2,1),(0,3)),((2,1),(1,0))),
 (((1,0),(0,3)),((2,1),(0,3))),
 (((3,2),(0,3)),((3,0),(2,3))),
 (((3,0),(0,1)),((3,0),(2,3))),
 (((0,3),(3,2)),((2,1),(3,0))),
 (((1,2),(2,3)),((0,1),(1,2))),
 (((2,3),(1,0)),((3,2),(0,1))),
]
n=256
hits=[]
t0=time.time()
for seed in range(2):
    P,okm0=gen_harm(n,seed*11+5)
    sols=[]
    for sys in SYS:
        X,conv=solveda(P,sys)
        okm=conv&inside_mask(P,X)
        sols.append((X,okm))
    for tri in itertools.combinations(range(len(SYS)),3):
        Xa,o1=sols[tri[0]];Xb,o2=sols[tri[1]];Xc,o3=sols[tri[2]]
        okm=o1&o2&o3
        if okm.sum()<n//3:continue
        Xa=Xa[okm];Xb=Xb[okm];Xc=Xc[okm];Pv=P[okm]
        # distinct?
        d01=torch.norm(Xa-Xb,dim=1);d02=torch.norm(Xa-Xc,dim=1);d12=torch.norm(Xb-Xc,dim=1)
        if ((d01<1e-3)|(d02<1e-3)|(d12<1e-3)).float().mean().item()>0.4:continue
        for vi in range(4):
            for vj in range(vi+1,4):
                a1=angPP(Pv[:,vi],Xa,Pv[:,vj])
                a2=angPP(Pv[:,vi],Xb,Pv[:,vj])
                a3=angPP(Pv[:,vi],Xc,Pv[:,vj])
                mx=torch.max(torch.max((a1-a2).abs(),(a1-a3).abs()),(a2-a3).abs())
                fr=(mx<2e-3).float().mean().item()
                if fr>0.9:
                    hits.append((tri,'cc%d%d'%(vi,vj),fr))
                    print('HIT triple',tri,'cc%d%d'%(vi,vj),'%.2f'%fr,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/xyz.pkl','wb'))
print('total',len(hits),flush=True)
