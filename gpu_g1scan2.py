import torch, pickle, time, itertools
dev='cuda'
torch.set_grad_enabled(False)
def gen_od(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+300)
    d=torch.rand(n,4,device=dev,generator=g)*0.8+0.2
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    A=torch.stack([d[:,0],torch.zeros(n,device=dev)],-1)
    C=torch.stack([-d[:,2],torch.zeros(n,device=dev)],-1)
    B=torch.stack([torch.zeros(n,device=dev),d[:,1]],-1)
    D=torch.stack([torch.zeros(n,device=dev),-d[:,3]],-1)
    ca=torch.cos(ang);sa=torch.sin(ang)
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],-1)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return torch.stack([rot(A)+tr,rot(B)+tr,rot(C)+tr,rot(D)+tr],1)
def angVX(P,X,v,o):
    # angle at vertex v of P, rays to X (batch n x 2) and to vertex o. v,o indices
    V=P[:,v];O=P[:,o]
    d1=X-V;d2=O-V
    n1=torch.norm(d1,dim=1);n2=torch.norm(d2,dim=1)
    cosv=(d1*d2).sum(1)/(n1*n2+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def resid2(P,X,sys):
    (a1,a2),(a3,a4)=sys
    r1=angVX(P,X,a1[0],a1[1])-angVX(P,X,a2[0],a2[1])
    r2=angVX(P,X,a3[0],a3[1])-angVX(P,X,a4[0],a4[1])
    return torch.stack([r1,r2],1)
def solve2(P,sys,iters=100):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid2(P,X,sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            r2=resid2(P,X+e,sys)
            J[:,:,j]=(r2-r)/eps
        try:
            step=torch.linalg.solve(J,r)
        except Exception:
            break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    return X
def inside_mask(P,X):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        Pi=P[:,i];Qi=P[:,(i+1)%4]
        cr=(Qi[:,0]-Pi[:,0])*(X[:,1]-Pi[:,1])-(Qi[:,1]-Pi[:,1])*(X[:,0]-Pi[:,0])
        s+=torch.sign(cr)
    return torch.abs(s)==4
# systems: pick angle-equality pairs that share structure. enumerate candidate systems
V=range(4)
def eqs():
    out=[]
    for v1 in V:
        for o1 in V:
            if o1==v1:continue
            for v2 in V:
                for o2 in V:
                    if o2==v2:continue
                    out.append(((v1,o1),(v2,o2)))
    return out
# dedupe trivial/self equations
alleq=[e for e in eqs() if e[0]!=e[1] and not (e[0][0]==e[1][0] and e[0][1]==e[1][1])]
print('eq count',len(alleq),flush=True)
# choose X-systems: pairs of equations; restrict to a sample for speed
import random
random.seed(0)
two_eq=[]
es=random.sample(alleq,40)
for i,e1 in enumerate(es):
    for e2 in es:
        if e1!=e2:
            two_eq.append((e1,e2))
random.shuffle(two_eq)
two_eq=two_eq[:80]
xsys_pool=[]
for sx in two_eq[:40]:
    for sy in two_eq[40:]:
        xsys_pool.append((sx,sy))
random.shuffle(xsys_pool)
hits=[]
t0=time.time()
n=512
for seed in range(6):
    P=gen_od(n,seed*7+1)
    for sys_pair in xsys_pool[:200]:
        xs,ys=sys_pair
        X=solve2(P,xs)
        Y=solve2(P,ys)
        convX=torch.max(torch.abs(resid2(P,X,xs)),dim=1).values<1e-3
        convY=torch.max(torch.abs(resid2(P,Y,ys)),dim=1).values<1e-3
        ok=convX&convY&inside_mask(P,X)&inside_mask(P,Y)
        if ok.sum()<n//4:continue
        Xv=X[ok];Yv=Y[ok];Pv=P[ok]
        if Xv.shape[0]<4:continue
        # distinct X!=Y
        dxy=torch.norm(Xv-Yv,dim=1)
        if (dxy<0.02).float().mean()>0.8:continue
        best=[]
        def coll(P1,P2,P3):
            v1=P2-P1;v2=P3-P1
            return torch.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])/(torch.norm(v1,dim=1)*torch.norm(v2,dim=1)+1e-9)
        for vi in range(4):
            cr=coll(Xv,Yv,Pv[:,vi])
            if torch.max(cr)<2e-3:best.append(('collXYV',vi,float(torch.max(cr))))
        # X,Y,E collinear
        d1=Pv[:,2]-Pv[:,0];d2=Pv[:,3]-Pv[:,1]
        den=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
        tt=((Pv[:,1,0]-Pv[:,0,0])*d2[:,1]-(Pv[:,1,1]-Pv[:,0,1])*d2[:,0])/(den+1e-12)
        E=Pv[:,0]+tt[:,None]*d1
        cr=coll(Xv,Yv,E)
        if torch.max(cr)<2e-3:best.append(('collXYE',None,float(torch.max(cr))))
        # XE=YE (E midpoint-ish / X,Y equidistant from E)
        dd_=torch.abs(torch.norm(Xv-E,dim=1)-torch.norm(Yv-E,dim=1))
        if torch.max(dd_)<2e-3:best.append(('XEqYE',None,float(torch.max(dd_))))
        # X,Y concyclic with opposite vertices hmm — test angle XAB hmm skip
        if best:
            hits.append((sys_pair,best,float(dxy.mean())))
            print('HIT',best,'sysidx',xsys_pool.index(sys_pair),flush=True)
    print('seed',seed,'done',time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/g1scan2.pkl','wb'))
print('total hits',len(hits),flush=True)
