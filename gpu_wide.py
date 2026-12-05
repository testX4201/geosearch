# wide two-level scan: X from angle system (harmonic quads); constructions:
#  feet F1..F4, reflections R1..R4 of X over sides, second-circle-intersections Q0..Q3, midpoints M0..M3 of XV
# incidence battery: collinearity triples (cross-type), lines through E, concyc of mixed sets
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
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def foot(X,A,B):
    v=B-A
    t=((X-A)*v).sum(1)/((v*v).sum(1)+1e-12)
    return A+t.unsqueeze(1)*v
def secondX(X,V):
    u=V-X
    t2=((X*X).sum(1)-1)/((u*u).sum(1)+1e-12)
    return X+t2.unsqueeze(1)*u
def cc4(W1,W2,W3,W4):
    # concyc test: W1W2W3 circle vs W4 via subtend equal/supp
    a1=angPP(W1,W2,W3);a2=angPP(W1,W4,W3)
    return torch.min((a1-a2).abs(),(a1+a2-3.14159265).abs())
print('wide scan',flush=True)
random.seed(71)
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
    for s in range(3):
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
    # constructions
    F=[foot(X,P[:,k],P[:,(k+1)%4]) for k in range(4)]
    R=[2*f-X for f in F]
    Q=[secondX(X,P[:,k]) for k in range(4)]
    M=[(X+P[:,k])/2 for k in range(4)]
    Xv=X[okm];Pv=P[okm];Ev=E[okm]
    # gather all constructed points (masked)
    pts={}
    for nm,arr in [('F',F),('R',R),('Q',Q),('M',M)]:
        for k in range(4): pts[nm+str(k)]=arr[k][okm]
    keys=list(pts.keys())
    def rep(tag,fr,sys):
        hits.append((sys,tag,fr));print('HIT',tag,'%.2f'%fr,sys,flush=True)
    # battery 1: concyc of same-type quadruples
    for nm in ['F','R','M']:
        d=cc4(pts[nm+'0'],pts[nm+'1'],pts[nm+'2'],pts[nm+'3'])
        fr=(d<2e-3).float().mean().item()
        if fr>0.95: rep(nm+'concyc',fr,sys)
    # battery 2: cross-type collinearities with E
    for a,b in itertools.combinations(keys,2):
        c=coll(pts[a],pts[b],Ev)
        fr=(c<2e-3).float().mean().item()
        if fr>0.97: rep('E_'+a+b,fr,sys)
    # battery 3: cross-type triple collinearities (sample to save time)
    random.shuffle(keys)
    cnt=0
    for a,b,c3 in itertools.combinations(keys[:10],3):
        cnt+=1
        if cnt>40: break
        c=coll(pts[a],pts[b],pts[c3])
        fr=(c<2e-3).float().mean().item()
        if fr>0.97: rep('coll_'+a+b+c3,fr,sys)
    # battery 4: reflection concyc with vertices: Rk concyclic with vertex triples — sample
    for k in range(4):
        for tri in itertools.combinations(range(4),3):
            vv=[Pv[:,t] for t in tri]
            d=cc4(vv[0],vv[1],vv[2],pts['R'+str(k)])
            fr=(d<2e-3).float().mean().item()
            if fr>0.97: rep('R%d_vccc%d%d%d'%(k,tri[0],tri[1],tri[2]),fr,sys)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/wide.pkl','wb'))
