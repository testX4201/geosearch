# inequality probe: X from angle system in harmonic quads; test whether distance-monomial
# differences keep CONSTANT SIGN across instances (potential geometric inequalities)
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def resid_da(P,X,eq1,eq2):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
    return torch.stack([r1,r2],1)
def solveda(P,sys,iters=70):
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
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/(den+1e-12)
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/(den+1e-12)
    return torch.stack([px,py],1)
print('ineq probe',flush=True)
random.seed(91)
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
def dist(X,V): return torch.norm(X-V,dim=1)
hits=[]
t0=time.time()
for sys in SYSP:
    rE=resid_da(P,E,sys[0],sys[1])
    if (torch.max(torch.abs(rE),dim=1).values<1e-6).float().mean().item()>0.9:
        continue
    X,cc=solveda(P,sys)
    far=torch.norm(X-E,dim=1)>0.05
    okm=(cc&far)&inside_mask(P,X)
    if okm.sum()<150:continue   # need nearly all instances for sign-consistency to mean anything
    Xv=X[okm];Pv=P[okm]
    d=[dist(Xv,Pv[:,k]) for k in range(4)]
    # candidate monomial sign tests
    tests={
      'XA*XC-XB*XD': d[0]*d[2]-d[1]*d[3],
      'XA*XB-XC*XD': d[0]*d[1]-d[2]*d[3],
      'XA*XD-XB*XC': d[0]*d[3]-d[1]*d[2],
      'XA+XC-XB-XD': d[0]+d[2]-d[1]-d[3],
      'XA+XB-XC-XD': d[0]+d[1]-d[2]-d[3],
      'XA-XC': d[0]-d[2],
      'XB-XD': d[1]-d[3],
    }
    for nm,val in tests.items():
        pos=(val>1e-4).float().mean().item()
        neg=(val<-1e-4).float().mean().item()
        if pos>0.98 or neg>0.98:
            # exclude trivially-equality cases: check variance nonzero
            hits.append((sys,nm,'pos' if pos>neg else 'neg'))
            print('SIGNHIT',nm,'pos' if pos>neg else 'neg',sys,flush=True)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/ineq.pkl','wb'))
