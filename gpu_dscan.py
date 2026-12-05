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
def angXX(P,X,a,b):
    U=P[:,a]-X;W=P[:,b]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('double-angle scan harmonic',flush=True)
single=[]
for v in range(4):
    for o in range(4):
        if o!=v:single.append((v,o))
# pair up single-angle-equalities: eq1 = (a1,a2) equality angle at a1[0] X-a1[1] hmm — each 'single' is (vertex,other) — an equality needs TWO singles hmm — interpret: constraint = angle(X,v1,o1)=angle(X,v2,o2) — pair of singles. then system = two such constraints.
import itertools
eqs=[]
for s1 in single:
    for s2 in single:
        if s2[0]==s1[0]:continue
        eqs.append((s1,s2))
eqs=list({tuple(sorted([str(e[0]),str(e[1])])):e for e in eqs}.values())
print('eq count',len(eqs),flush=True)
hits=[]
t0=time.time()
n=256
cnt=0
for seed in range(3):
    P,okm0=gen_harm(n,seed*11+5)
    for i in range(len(eqs)):
        for j in range(i+1,min(i+40,len(eqs))):
            cnt+=1
            if cnt%7!=seed:continue  # thin sampling for speed
            eq1,eq2=eqs[i],eqs[j]
            if len({eq1[0][0],eq1[1][0],eq2[0][0],eq2[1][0]})<3:continue
            X,conv=solveda(P,(eq1,eq2))
            okm=conv&inside_mask(P,X)
            if okm.sum()<n//3:continue
            Xv=X[okm];Pv=P[okm]
            s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
            s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
            fr1=(s1.abs()<2e-3).float().mean().item()
            fr2=(s2.abs()<2e-3).float().mean().item()
            if fr1>0.9 or fr2>0.9:
                hits.append((eq1,eq2,fr1,fr2))
                print('HIT',eq1,eq2,'%.2f %.2f'%(fr1,fr2),flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/dscan.pkl','wb'))
print('total',len(hits),flush=True)
