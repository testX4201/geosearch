import torch, time, pickle
dev='cuda'
torch.set_grad_enabled(False)
idx={c:i for i,c in enumerate('ABCD')}
def angat(p,v,q):
    d1=p-v;d2=q-v
    return torch.acos(torch.clamp((d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12),-1,1))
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
def solve_sys(Vp,resfun,niter=250):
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
def inside_mask(P,V):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        p1=V[:,i];p2=V[:,(i+1)%4]
        cr=(p2[:,0]-p1[:,0])*(P[:,1]-p1[:,1])-(p2[:,1]-p1[:,1])*(P[:,0]-p1[:,0])
        s=s+torch.sign(cr)
    return s.abs()>3.5
def slotang(X,V,s):
    return angat(X,V[:,idx[s[0]]],V[:,idx[s[1]]])
def lineinter(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    cross=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    cross=torch.where(cross.abs()<1e-12,torch.ones_like(cross)*1e-12,cross)
    t=((P3-P1)[:,0]*d2[:,1]-(P3-P1)[:,1]*d2[:,0])/cross
    return P1+t.unsqueeze(-1)*d1
t0=time.time()
systems=[
 ((('A','B'),('C','D'),('B','C'),('D','A')),'IMO'),
 ((('B','A'),('D','C'),('C','B'),('A','D')),'ROTA'),
 ((('A','D'),('C','B'),('D','C'),('B','A')),'MIRROR'),
]
V0=genqh(600,0)
sols={}
convs={}
for (s1a,s1b,s2a,s2b),nm in systems:
    def resfun(X,V,s1a=s1a,s1b=s1b,s2a=s2a,s2b=s2b):
        return torch.stack([slotang(X,V,s1a)-slotang(X,V,s1b),slotang(X,V,s2a)-slotang(X,V,s2b)],-1)
    X,rn,Vbig=solve_sys(V0,resfun)
    conv=(rn<1e-7)&inside_mask(X,Vbig)
    sols[nm]=X;convs[nm]=conv
    print(nm,'conv',round(conv.float().mean().item(),2),flush=True)
Vbig=torch.cat([V0]*3,0)
both=convs['IMO']&convs['ROTA']
print('both conv frac',round(both.float().mean().item(),2),flush=True)
X=sols['IMO'];Y=sols['ROTA']
Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
P=lineinter(Va,Vc,Vb,Vd)
scale=(Vbig.max(dim=1).values-Vbig.min(dim=1).values).norm(dim=-1)+1e-9
def collinear(P1,P2,P3):
    return ((P2-P1)[:,0]*(P3-P1)[:,1]-(P2-P1)[:,1]*(P3-P1)[:,0]).abs()
tests={}
tests['XYP-coll']=(collinear(X,Y,P)/scale<2e-3)
M=(X+Y)/2
tests['MXY-onAC']=(collinear(M,Va,Vc)/scale<2e-3)
tests['MXY-onBD']=(collinear(M,Vb,Vd)/scale<2e-3)
def parallel(P1,P2,L1,L2):
    d1=P2-P1;d2=L2-L1
    cr=(d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]).abs()/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12)
    return cr<2e-3
for nm,(l1,l2) in [('AC',(Va,Vc)),('BD',(Vb,Vd)),('AB',(Va,Vb)),('CD',(Vc,Vd)),('BC',(Vb,Vc)),('DA',(Vd,Va))]:
    tests['XYpar'+nm]=parallel(X,Y,l1,l2)
tests['PXeqPY']=(((X-P).norm(dim=-1)-(Y-P).norm(dim=-1)).abs()/scale<2e-3)
nb=max(both.float().sum().item(),1)
for k,m in tests.items():
    fr=(m&both).float().sum().item()/nb
    if fr>0.6:print('XYREL',k,round(fr,2),flush=True)
print('done',round(time.time()-t0),flush=True)
