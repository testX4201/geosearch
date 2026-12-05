# two-point scan: X from double-angle system1, Y from system2, same harmonic quad — scan joint relations
import torch, pickle, time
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
    # angle at V hmm — vectors U-V, W-V
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('two-point scan',flush=True)
# DA-systems: use the 13 verified hit systems from dscan hmm — plus a few non-hit ones for variety — hardcode several
SYS=[
 (((1,0),(0,3)),((3,2),(1,0))),
 (((2,1),(0,3)),((2,1),(1,0))),
 (((1,0),(0,3)),((2,1),(0,3))),
 (((3,2),(0,3)),((3,0),(2,3))),
 (((3,0),(0,1)),((3,0),(1,2))),
]
n=256
hits=[]
t0=time.time()
for seed in range(3):
    P,okm0=gen_harm(n,seed*11+5)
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
            same=(d<1e-3).float().mean().item()
            if same>0.5:continue
            # scan joint incidences: Xa,Xb concyclic with pairs of vertices hmm — simplest: angle AXaXb vs CXaXb hmm — check collinear with vertices
            rels={}
            for vi,vn in enumerate('ABCD'):
                # Xa,Xb,V collinear?
                cr=(Xb[:,0]-Xa[:,0])*(Pv[:,vi,1]-Xa[:,1])-(Xb[:,1]-Xa[:,1])*(Pv[:,vi,0]-Xa[:,0])
                sc2=(torch.norm(Xb-Xa,dim=1)*torch.norm(Pv[:,vi]-Xa,dim=1))+1e-12
                rels['col%d'%vi]=(cr/sc2).abs()
            # concyclic Xa Xb with vertex pairs: angle AXaB = AXbB hmm — test angle(Xa,A,B)=angle(Xb,A,B) hmm — subtend
            for vi in range(4):
                for vj in range(vi+1,4):
                    a1=angPP(Pv[:,vi],Xa,Pv[:,vj])
                    a2=angPP(Pv[:,vi],Xb,Pv[:,vj])
                    rels['cc%d%d'%(vi,vj)]=(a1-a2).abs()
            for k,v in rels.items():
                fr=(v<2e-3).float().mean().item()
                if fr>0.9:
                    hits.append((i,j,k,fr))
                    print('HIT sys%d sys%d'%(i,j),k,'%.2f'%fr,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/xyscan.pkl','wb'))
print('total',len(hits),flush=True)
