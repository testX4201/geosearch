# isogonal-pair scan: X from angle system (harmonic); check X has isogonal conjugate Y (batched);
# test NON-closure incidences of the pair: XY through E, midpoint XY on diagonals/vertices-lines, XY parallel sides/diagonals
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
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
def solveda(P,sys):
    return solveda_x0(P,sys,P.mean(1).clone())
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/(den+1e-12)
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/(den+1e-12)
    return torch.stack([px,py],1)
def coll(A,B,C):
    v=B-A
    return torch.abs(v[:,0]*(A[:,1]-C[:,1])-(A[:,0]-C[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
def norm1(v):
    return v/(torch.norm(v,dim=1,keepdim=True)+1e-12)
def isogdir_g(V,X,Va,Vb):
    d1=norm1(Va-V);d2=norm1(Vb-V);dx=norm1(X-V)
    bis=norm1(d1+d2)
    return 2*((dx*bis).sum(1,keepdim=True))*bis-dx
def lineX_d(P1,d1,P2,d2):
    M=torch.stack([torch.stack([d1[:,0],-d2[:,0]],1),torch.stack([d1[:,1],-d2[:,1]],1)],1)
    rhs=(P2-P1).unsqueeze(2)
    try: t=torch.linalg.solve(M,rhs)
    except Exception: return None
    return P1+t[:,0,:]*d1
def isogconj(P,X):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    iA=isogdir_g(A,X,D,B);iB=isogdir_g(B,X,A,C)
    Y=lineX_d(A,iA,B,iB)
    if Y is None: return None,None
    iC=isogdir_g(C,X,B,D);iD=isogdir_g(D,X,C,A)
    # err: dist from Y to lines C+iC, D+iD
    def dpl(Pt,O,d):
        return torch.abs((d[:,0]*(O[:,1]-Pt[:,1])-(O[:,0]-Pt[:,0])*d[:,1])/(torch.norm(d,dim=1)+1e-12))
    err=torch.maximum(dpl(Y,C,iC),dpl(Y,D,iD))
    return Y,err
print('isog scan',flush=True)
random.seed(83)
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
    X=Xc
    far=torch.norm(X-E,dim=1)>0.05
    okm=(cc&far)&inside_mask(P,X)
    if okm.sum()<n//5:continue
    Y,err=isogconj(P,X)
    if Y is None: continue
    conj=(err<1e-6)&okm
    frconj=conj.float().sum().item()/max(1,okm.float().sum().item())
    if frconj<0.7: continue   # X lacks isogonal conjugate — nothing beyond closure anyway
    print('SYS has conjugate frac %.2f'%frconj,sys,flush=True)
    Xv=X[conj];Yv=Y[conj];Pv=P[conj];Ev=E[conj]
    A,B,C,D=Pv[:,0],Pv[:,1],Pv[:,2],Pv[:,3]
    def rep(tag,fr):
        hits.append((sys,tag,fr));print('HIT',tag,'%.2f'%fr,sys,flush=True)
    # XY through E
    c=coll(Xv,Yv,Ev);fr=(c<2e-3).float().mean().item()
    if fr>0.95: rep('XYthroughE',fr)
    # midpoint of XY collinearities with vertex pairs / diagonals
    mid=(Xv+Yv)/2
    for a,b in itertools.combinations(range(4),2):
        c=coll(mid,Pv[:,a],Pv[:,b])
        fr=(c<2e-3).float().mean().item()
        if fr>0.95: rep('midXY_v%d%d'%(a,b),fr)
    # midpoint on lines through E hmm — XY parallel to sides/diags: compare directions
    vXY=norm1(Yv-Xv)
    for a,b,nm in [(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(0,3,'DA'),(0,2,'AC'),(1,3,'BD')]:
        vv=norm1(Pv[:,b]-Pv[:,a])
        cr=torch.abs(vXY[:,0]*vv[:,1]-vXY[:,1]*vv[:,0])
        fr=(cr<2e-3).float().mean().item()
        if fr>0.95: rep('XYpar_'+nm,fr)
    # X,Y equidistant hmm — XE=YE?
    dd=torch.abs(torch.norm(Xv-Ev,dim=1)-torch.norm(Yv-Ev,dim=1))
    fr=(dd<2e-3).float().mean().item()
    if fr>0.95: rep('XEeqYE',fr)
    # X,Y,E hmm — Y inside too? symmetric: does Y satisfy any angle relation — skip
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/isog.pkl','wb'))
