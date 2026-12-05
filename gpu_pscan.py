import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_mscan.py').read().split("print('metric-only scan")[0].replace("def resid2m","def _unused_resid2m").replace("def solve2m","def _unused_solve2m"))
def residp(P,X,ppair,rpair,sp):
    dd=dists(P,X)
    ss=sides(P)
    # constraint1: XA*XC hmm — product ppair = product of sides sp01*sp23 hmm — dimensional mismatch but scan anyway scaled hmm — use ratio of products: (dd_a*dd_c)/(dd_b*dd_d) vs side ratio — mixed product-ratio constraint
    r1=dd[:,ppair[0]]*dd[:,ppair[1]]/(dd[:,rpair[0]]*dd[:,rpair[1]]+1e-12)-ss[(sp[0],sp[1])]*ss[(sp[2],sp[3])]/(ss[(sp[1],sp[2])]*ss[(sp[3],sp[0])]+1e-12)
    # constraint2: sum of squares ratio hmm — (XA^2+XC^2)/(XB^2+XD^2) hmm — no — use angle equality as second constraint — hybrid: keep one angle equality hmm — NO — pure metric: XA+XC vs XB+XD ratio hmm
    r2=(dd[:,ppair[0]]+dd[:,ppair[1]])/(dd[:,rpair[0]]+dd[:,rpair[1]]+1e-12)-(ss[(sp[0],sp[1])]+ss[(sp[2],sp[3])])/(ss[(sp[1],sp[2])]+ss[(sp[3],sp[0])]+1e-12)
    return torch.stack([r1,r2],1)
def solvep(P,sys,iters=90):
    X=P.mean(1).clone()
    for it in range(iters):
        r=residp(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(residp(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(residp(P,X,*sys)),dim=1).values<1e-3
    return X,conv
print('power/product scan',flush=True)
opp=[(0,2),(1,3)]
sps4=[(0,1,2,3),(1,2,3,0)]
hits=[]
t0=time.time()
n=256
for seed in range(4):
    P=gen_cyc(n,seed*17+3)
    for pp in opp:
        rp=(1,3) if pp==(0,2) else (0,2)
        for sp in sps4:
            sys=(pp,rp,sp)
            X,conv=solvep(P,sys)
            okm=conv&inside_mask(P,X)
            if okm.sum()<n//4:continue
            Xv=X[okm];Pv=P[okm]
            s1=angXX(Pv,Xv,0,1)+angXX(Pv,Xv,2,3)-3.14159265
            s2=angXX(Pv,Xv,0,3)+angXX(Pv,Xv,1,2)-3.14159265
            fr1=(s1.abs()<2e-3).float().mean().item()
            fr2=(s2.abs()<2e-3).float().mean().item()
            if fr1>0.9 or fr2>0.9:
                hits.append((pp,rp,sp,fr1,fr2))
                print('HIT',pp,rp,sp,'%.2f %.2f'%(fr1,fr2),flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/pscan.pkl','wb'))
print('total',len(hits),flush=True)
