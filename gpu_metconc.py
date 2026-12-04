# metric conclusions at angle-constraint points: X defined by pure angle systems (IMO-type),
# test collinearity with notable points, on-diagonal, ratio relations
import torch, itertools, time, pickle
dev='cuda'
torch.set_grad_enabled(False)
idx={c:i for i,c in enumerate('ABCD')}
def angat(p,v,q):
    d1=p-v;d2=q-v
    return torch.acos(torch.clamp((d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12),-1,1))
def genq(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed)
    P=torch.rand(n,4,2,device=dev,generator=g)*2-0.5
    cen=P.mean(1,keepdim=True)
    ang=torch.atan2(P[:,:,1]-cen[:,:,1],P[:,:,0]-cen[:,:,0])
    order=ang.argsort(1)
    return torch.gather(P,1,order.unsqueeze(-1).expand(-1,-1,2))
def genqh(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+200)
    A=torch.rand(n,2,device=dev,generator=g)-0.5
    B=torch.rand(n,2,device=dev,generator=g)-0.5
    C=torch.rand(n,2,device=dev,generator=g)-0.5
    base=torch.rand(n,2,device=dev,generator=g)-0.5
    direc=torch.rand(n,2,device=dev,generator=g)-0.5
    direc=direc/(direc.norm(dim=-1,keepdim=True)+1e-9)
    def prod(t):
        D=base+t.unsqueeze(-1)*direc
        AB=(A-B).norm(dim=-1);CD=(C-D).norm(dim=-1);BC=(B-C).norm(dim=-1);DA=(D-A).norm(dim=-1)
        return AB*CD-BC*DA
    lo=torch.zeros(n,device=dev);hi=torch.ones(n,device=dev)*3
    for _ in range(60):
        mid=(lo+hi)/2
        pos=prod(mid)>0
        lo=torch.where(pos,lo,mid);hi=torch.where(pos,mid,hi)
    D=base+((lo+hi)/2).unsqueeze(-1)*direc
    P=torch.stack([A,B,C,D],1)
    cen=P.mean(1,keepdim=True)
    ang=torch.atan2(P[:,:,1]-cen[:,:,1],P[:,:,0]-cen[:,:,0])
    order=ang.argsort(1)
    return torch.gather(P,1,order.unsqueeze(-1).expand(-1,-1,2))
def solve_batch(Vp,resfun,niter=200):
    X=torch.cat([Vp.mean(1),Vp.mean(1)+0.15,Vp.mean(1)-0.15],0).clone()
    Vbig=torch.cat([Vp]*3,0)
    h=1e-6
    for it in range(niter):
        with torch.no_grad():
            r=resfun(X,Vbig)
            if (r.norm(dim=-1)<1e-12).all():break
            Xh1=X.clone();Xh1[:,0]+=h
            Xh2=X.clone();Xh2[:,1]+=h
            r1=resfun(Xh1,Vbig);r2=resfun(Xh2,Vbig)
            J=torch.stack([(r1-r)/h,(r2-r)/h],-1)
            step=torch.linalg.pinv(J.nan_to_num()).bmm((-r).unsqueeze(-1)).squeeze(-1).nan_to_num()
            nrm=step.norm(dim=-1,keepdim=True)
            step=step*torch.clamp(nrm,max=0.25)/(nrm+1e-12)
            X=X+step
    with torch.no_grad():
        r=resfun(X,Vbig).nan_to_num()
    return X,r.norm(dim=-1),Vbig
def inside_mask(X,V):
    s=torch.zeros(X.shape[0],device=dev)
    for i in range(4):
        p1=V[:,i];p2=V[:,(i+1)%4]
        cr=(p2[:,0]-p1[:,0])*(X[:,1]-p1[:,1])-(p2[:,1]-p1[:,1])*(X[:,0]-p1[:,0])
        s=s+torch.sign(cr)
    return s.abs()>3.5
def lineinter(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    cross=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    cross=torch.where(cross.abs()<1e-12,torch.ones_like(cross)*1e-12,cross)
    t=((P3-P1)[:,0]*d2[:,1]-(P3-P1)[:,1]*d2[:,0])/cross
    return P1+t.unsqueeze(-1)*d1
def run(gen,name):
    t0=time.time()
    slots=[('A','B'),('A','C'),('A','D'),('B','A'),('B','C'),('B','D'),('C','A'),('C','B'),('C','D'),('D','A'),('D','B'),('D','C')]
    hits=[]
    cnt=0
    for s1,s2 in itertools.combinations(slots,2):
        if s1[0]==s2[0]:continue
        cnt+=1
        def resfun(X,V,s1=s1,s2=s2):
            a1=angat(X,V[:,idx[s1[0]]],V[:,idx[s1[1]]])
            a2=angat(X,V[:,idx[s2[0]]],V[:,idx[s2[1]]])
            return torch.stack([a1-a2,torch.zeros_like(a1)],-1)  # one constraint — 1-param family — WRONG, need pairs
        # skip — single angle constraint gives curve not point — need 2 angle eqs
        if cnt>0:break
    print('design: need pairs of angle constraints — using IMO-pairs',flush=True)
    # scan pairs of angle-slot constraints like before but test METRIC conclusions
    cpairs=list(itertools.combinations(slots,2))
    systems=[]
    for c1 in cpairs[:80]:
        for c2 in cpairs[:80]:
            if c1[0][0]==c2[0][0] or c1[1][0]==c2[1][0]:continue
            systems.append((c1,c2))
    print('scanning',len(systems[:600]),'systems',flush=True)
    for ci,(c1,c2) in enumerate(systems[:600]):
        def resfun(X,V,c1=c1,c2=c2):
            a1=angat(X,V[:,idx[c1[0][0]]],V[:,idx[c1[0][1]]])-angat(X,V[:,idx[c1[1][0]]],V[:,idx[c1[1][1]]])
            a2=angat(X,V[:,idx[c2[0][0]]],V[:,idx[c2[0][1]]])-angat(X,V[:,idx[c2[1][0]]],V[:,idx[c2[1][1]]])
            return torch.stack([a1,a2],-1)
        V0=gen(250,0)
        X,rn,Vbig=solve_batch(V0,resfun)
        conv=(rn<1e-7)&inside_mask(X,Vbig)
        nc=conv.float().sum().item()
        if nc<30:continue
        Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
        # metric conclusions: (1) X on diagonal AC or BD; (2) X collinear with diagonal intersection P and midpoint; (3) XA*XC=XB*XD; (4) XA/XB=XC/XD
        P=lineinter(Va,Vc,Vb,Vd)
        def distline(Pt,L1,L2):
            d=L2-L1
            return ((Pt-L1)[:,0]*d[:,1]-(Pt-L1)[:,1]*d[:,0]).abs()/(d.norm(dim=-1)+1e-12)
        scale=(Vbig.max(dim=1).values-Vbig.min(dim=1).values).norm(dim=-1)
        onac=(distline(X,Va,Vc)/scale<2e-3)&conv
        onbd=(distline(X,Vb,Vd)/scale<2e-3)&conv
        xa=(X-Va).norm(dim=-1);xb=(X-Vb).norm(dim=-1);xc=(X-Vc).norm(dim=-1);xd=(X-Vd).norm(dim=-1)
        rprod=((xa*xc-xb*xd).abs()/(xa*xd+1e-12)<2e-3)&conv
        rratio=((xa/(xb+1e-12)-xc/(xd+1e-12)).abs()<2e-3)&conv
        ncd=max(nc,1)
        f1=onac.float().sum().item()/ncd;f2=onbd.float().sum().item()/ncd
        f3=rprod.float().sum().item()/ncd;f4=rratio.float().sum().item()/ncd
        strong=[]
        if f1>0.7:strong.append(('onAC',round(f1,2)))
        if f2>0.7:strong.append(('onBD',round(f2,2)))
        if f3>0.7:strong.append(('prod',round(f3,2)))
        if f4>0.7:strong.append(('ratio',round(f4,2)))
        if strong:
            print('METCON-%s'%name,c1,c2,strong,'conv',round(nc/250,2),flush=True)
            hits.append((name,c1,c2,strong))
    print('metcon',name,'done:',len(hits),'in',round(time.time()-t0),flush=True)
    return hits
t0=time.time()
allh=[]
allh+=run(genq,'GEN')
allh+=run(genqh,'QH')
pickle.dump(allh,open('/tmp/metcon.pkl','wb'))
print('ALLDONE',len(allh),round(time.time()-t0),flush=True)
