# pedal scan: X from angle system in harmonic quads; feet of perpendiculars from X to the 4 sides;
# test incidences: concyc of feet, collinearity of foot triples, foot-lines through E, Simson-type
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
exec(open('gpu_2level2.py').read().split("print('two-level")[0].split('print(')[0] if False else '')
def resid_da(P,X,eq1,eq2):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
    return torch.stack([r1,r2],1)
def solveda_x0(P,sys,X0,iters=70):
    X=X0.clone()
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
def solveda(P,sys,iters=70):
    return solveda_x0(P,sys,P.mean(1).clone(),iters)
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/(den+1e-12)
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/(den+1e-12)
    return torch.stack([px,py],1)
def coll(A,B,C):
    v=B-A
    return torch.abs(v[:,0]*(A[:,1]-C[:,1])-(A[:,0]-C[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def foot(X,A,B):
    # foot of perpendicular from X to line AB, batched
    v=B-A
    t=((X-A)*v).sum(1)/((v*v).sum(1)+1e-12)
    return A+t.unsqueeze(1)*v
print('pedal scan v2',flush=True)
random.seed(61)
CONS=[]
for v in range(4):
    for w in range(4):
        if v==w:continue
        for o1 in range(4):
            if o1==v:continue
            for o2 in range(4):
                if o2==w:continue
                CONS.append(((v,o1),(w,o2)))
random.shuffle(CONS)
CONS=CONS[:144]
SYSP=[]
while len(SYSP)<160:
    c1=random.choice(CONS);c2=random.choice(CONS)
    if c1==c2:continue
    SYSP.append((c1,c2))
n=256
P,okm0=gen_harm(n,5)
E=lineX_gpu(P[:,0],P[:,2],P[:,1],P[:,3])
hits=[]
t0=time.time()
for sys in SYSP:
    rE=resid_da(P,E,sys[0],sys[1])
    if (torch.max(torch.abs(rE),dim=1).values<1e-6).float().mean().item()>0.9:
        continue
    Xc,cc=solveda(P,sys)
    best_X=Xc.clone();best_c=cc.clone()
    bd=(torch.norm(Xc-E,dim=1))*cc.float()
    g=torch.Generator(device=dev).manual_seed(hash(str(sys))%100000)
    for s in range(4):
        X0=P.mean(1)+(torch.rand(P.shape[0],2,device=dev,generator=g)-0.5)*1.4
        X2,c2=solveda_x0(P,sys,X0)
        d2=(torch.norm(X2-E,dim=1))*c2.float()
        imp=(d2>bd)
        best_X=torch.where(imp.unsqueeze(1),X2,best_X)
        best_c=best_c|(imp&c2)
        bd=torch.where(imp,d2,bd)
    X=best_X
    far=torch.norm(X-E,dim=1)>0.05
    okm=(best_c&far)&inside_mask(P,X)
    if okm.sum()<n//5:continue
    F=[foot(X,P[:,k],P[:,(k+1)%4]) for k in range(4)]  # feet on sides AB,BC,CD,DA
    Xv=X[okm];Pv=P[okm];Ev=E[okm]
    Fv=[f[okm] for f in F]
    # test 1: four feet concyclic — pairwise subtend test: ang F0F1F3 hmm — test via equal subtend of pairs
    a1=angPP(Fv[0],Fv[1],Fv[2]);a2=angPP(Fv[0],Fv[3],Fv[2])
    fr=(torch.min((a1-a2).abs(),(a1+a2-3.14159265).abs())<2e-3).float().mean().item()
    if fr>0.95: hits.append((sys,'feetconcyc',fr));print('HIT feetconcyc','%.2f'%fr,sys,flush=True)
    # test 2: foot triples collinear (Simson-like)
    for i,j,k in itertools.combinations(range(4),3):
        c=coll(Fv[i],Fv[j],Fv[k])
        fr=(c<2e-3).float().mean().item()
        if fr>0.95: hits.append((sys,'feetcoll%d%d%d'%(i,j,k),fr));print('HIT feetcoll%d%d%d'%(i,j,k),'%.2f'%fr,sys,flush=True)
    # test 3: lines through pairs of feet pass through E
    for i,j in itertools.combinations(range(4),2):
        c=coll(Fv[i],Fv[j],Ev)
        fr=(c<2e-3).float().mean().item()
        if fr>0.95: hits.append((sys,'feetE%d%d'%(i,j),fr));print('HIT feetE%d%d'%(i,j),'%.2f'%fr,sys,flush=True)
    # test 4: foot collinear with vertex pairs
    for i in range(4):
        for a,b in itertools.combinations(range(4),2):
            if {a,b}=={i,(i+1)%4}: continue  # own-side definitional artifact
            c=coll(Fv[i],Pv[:,a],Pv[:,b])
            fr=(c<2e-3).float().mean().item()
            if fr>0.95: hits.append((sys,'fq%d_v%d%d'%(i,a,b),fr));print('HIT fq%d_v%d%d'%(i,a,b),'%.2f'%fr,sys,flush=True)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/pedal.pkl','wb'))
