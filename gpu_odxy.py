# xy4: systematic shared-constraint pair scan with locus-circle prefilter
# generate many system pairs sharing exactly one constraint; skip pairs whose shared locus is circle-through-pair hmm — approximate by scanning and reporting hits+shared constraint for manual triage
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
exec(open('gpu_odscan.py').read().split('P=gen_od')[0].split('import')[0] if False else '')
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
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def gen_od(n,seed):
    # orthodiagonal quads: diagonals perpendicular. P=intersection at origin-ish
    # vertices on two perpendicular lines through intersection point
    g=torch.Generator(device=dev).manual_seed(seed+300)
    d=torch.rand(n,4,device=dev,generator=g)*0.8+0.2  # distances along axes
    ang=torch.rand(n,device=dev,generator=g)*6.28318  # rotation
    flip=torch.rand(n,2,device=dev,generator=g)>0.5
    # A=(d0,0) along diag1, C=(-d2,0) other direction; B=(0,d1),D=(0,-d3) diag2 perpendicular
    A=torch.stack([d[:,0],torch.zeros(n,device=dev)],-1)
    C=torch.stack([-d[:,2],torch.zeros(n,device=dev)],-1)
    B=torch.stack([torch.zeros(n,device=dev),d[:,1]],-1)
    D=torch.stack([torch.zeros(n,device=dev),-d[:,3]],-1)
    ca=torch.cos(ang);sa=torch.sin(ang)
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],-1)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return torch.stack([rot(A)+tr,rot(B)+tr,rot(C)+tr,rot(D)+tr],1)
print('odxy systematic',flush=True)
# all angle-equality constraints: ((v,o1),(w,o2)) hmm — vertex v rays X,o1 equals vertex w rays X,o2 — v,w in 0..3, o1!=v, o2!=w
CONS=[]
for v in range(4):
    for w in range(4):
        if v==w:continue
        for o1 in range(4):
            if o1==v:continue
            for o2 in range(4):
                if o2==w:continue
                CONS.append(((v,o1),(w,o2)))
random.seed(7)
random.shuffle(CONS)
CONS=CONS[:40]
# systems = pairs of constraints sharing hmm — build systems: pick random pairs
random.seed(11)
SYSP=[]
while len(SYSP)<24:
    c1=random.choice(CONS);c2=random.choice(CONS)
    if c1==c2:continue
    SYSP.append((c1,c2))
n=256
hits=[]
t0=time.time()
P=gen_od(n,5)
okm0=convex_mask(P) if 'convex_mask' in dir() else torch.ones(n,dtype=torch.bool,device=dev)
# solve all systems once
sols=[]
for sys in SYSP:
    X,conv=solveda(P,sys)
    okm=conv&inside_mask(P,X)
    sols.append((X,okm,sys))
# pairs sharing exactly one constraint
for i in range(len(SYSP)):
    for j in range(i+1,len(SYSP)):
        s1=set(SYSP[i]);s2=set(SYSP[j])
        shared=s1&s2
        if len(shared)!=1:continue
        Xi,oi,_=sols[i];Xj,oj,_=sols[j]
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
                if fr>0.95:
                    hits.append((SYSP[i],SYSP[j],tuple(shared)[0],'cc%d%d'%(vi,vj),fr))
                    print('HIT shared',tuple(shared)[0],'cc%d%d'%(vi,vj),'%.2f'%fr,flush=True)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/xy4.pkl','wb'))
