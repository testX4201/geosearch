# mixed constraint scan: X inside harmonic quads defined by ONE angle equality + ONE distance-ratio condition
# ratio condition: XA/XB = f(sides) — test forms: =AB/CD, =AD/BC, =BC/AB hmm — randomized side-ratio pairs
import torch, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def residmix(P,X,ac,mr):
    # ac: ((v,o1),(w,o2)) angle constraint; mr: (i,j,k,l) meaning Xi/Xj = side(k)/side(l) hmm — encode target ratio separately
    r1=angVX(P,X,ac[0][0],ac[0][1])-angVX(P,X,ac[1][0],ac[1][1])
    i,j=mr[0],mr[1]
    di=torch.norm(X-P[:,i],dim=1);dj=torch.norm(X-P[:,j],dim=1)
    r2=di/(dj+1e-9)-mr[2]
    return torch.stack([r1,r2],1)
def sideL(P,a,b):
    return torch.norm(P[:,a]-P[:,b],dim=1)
def solvedmix(P,ac,mr,iters=80):
    X=P.mean(1).clone()
    eps=1e-5
    for it in range(iters):
        r=residmix(P,X,ac,mr)
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for jj,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,jj]=(residmix(P,X+e,ac,mr)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-5:break
    conv=torch.max(torch.abs(residmix(P,X,ac,mr)),dim=1).values<1e-3
    return X,conv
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
OUT=open('mixed_hits.log','w',buffering=1)
print('mixed scan',flush=True)
random.seed(53)
n=256
t0=time.time();tested=0;hits=0
P,okm0=gen_harm(n,5)
E=lineX_gpu(P[:,0],P[:,2],P[:,1],P[:,3])
CONS=[]
for v in range(4):
    for w in range(4):
        if v==w:continue
        for o1 in range(4):
            if o1==v:continue
            for o2 in range(4):
                if o2==w:continue
                CONS.append(((v,o1),(w,o2)))
SIDES=[(0,1),(1,2),(2,3),(0,3),(0,2),(1,3)]
for trial in range(2500):
    ac=random.choice(CONS)
    i,j=random.sample(range(4),2)
    sa,sb=random.choice(SIDES),random.choice(SIDES)
    # target ratio = len(sa)/len(sb) per instance
    ratio=sideL(P,*sa)/(sideL(P,*sb)+1e-9)
    mr=(i,j,ratio)
    tested+=1
    X,cc=solvedmix(P,ac,mr)
    far=torch.norm(X-E,dim=1)>0.05
    okm=(cc&far)&inside_mask(P,X)
    if okm.sum()<n//4:continue
    Xv=X[okm];Pv=P[okm];Ev=E[okm]
    # metric tests
    d=[torch.norm(Xv-Pv[:,k],dim=1) for k in range(4)]
    tests={
      'XAeqXC': (d[0]-d[2]).abs(), 'XBeqXD': (d[1]-d[3]).abs(),
      'prod1324': (d[0]*d[2]-d[1]*d[3]).abs(),
    }
    for nm,val in tests.items():
        fr=(val<1e-3).float().mean().item()
        if fr>0.97:
            hits+=1;OUT.write('HIT %s %.3f %s %s %s %s\n'%(nm,fr,ac,i,j,sa+sb))
            print('HIT',nm,'%.2f'%fr,ac,'ratio%d%d'%(i,j),sa,sb,flush=True)
    # incidence: X on diagonal lines
    for a,b,nm in [(0,2,'AC'),(1,3,'BD')]:
        c=coll(Xv,Pv[:,a],Pv[:,b])
        fr=(c<1e-3).float().mean().item()
        if fr>0.97:
            hits+=1;OUT.write('HIT ondiag%s %.3f %s %s %s %s\n'%(nm,fr,ac,i,j,sa+sb))
            print('HIT ondiag',nm,'%.2f'%fr,ac,'ratio%d%d'%(i,j),sa,sb,flush=True)
    # angle relations at X: AXB+CXD=180?
    a1=angPP(Pv[:,0],Xv,Pv[:,1]);a2=angPP(Pv[:,2],Xv,Pv[:,3])
    fr=((a1+a2-3.14159265).abs()<1e-3).float().mean().item()
    if fr>0.97:
        hits+=1;OUT.write('HIT angsupp %.3f %s %s %s %s\n'%(fr,ac,i,j,sa+sb))
        print('HIT angsupp','%.2f'%fr,ac,'ratio%d%d'%(i,j),sa,sb,flush=True)
print('DONE tested',tested,'hits',hits,'time','%.0f'%(time.time()-t0),flush=True)
