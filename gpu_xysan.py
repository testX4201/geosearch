# coupled two-point systems: X,Y inside quad, angle constraints mixing X,Y
# 4 equations, 4 unknowns — scan for angle-sum/symmetric conclusions at both points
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
def solve4(Vp,resfun,niter=250):
    # Z is n,4 — flattened X,Y
    cen=Vp.mean(1)
    Z=torch.cat([torch.cat([cen,cen+0.1],-1),torch.cat([cen+0.1,cen-0.1],-1),torch.cat([cen-0.1,cen+0.1],-1)],0)
    Vbig=torch.cat([Vp]*3,0)
    h=1e-6
    for it in range(niter):
        with torch.no_grad():
            r=resfun(Z,Vbig)
            if (r.norm(dim=-1)<1e-12).all():break
            J=torch.zeros(Z.shape[0],4,4,device=dev)
            for k in range(4):
                Zh=Z.clone();Zh[:,k]+=h
                rh=resfun(Zh,Vbig)
                J[:,:,k]=(rh-r)/h
            step=torch.linalg.pinv(J.nan_to_num()).bmm((-r).unsqueeze(-1)).squeeze(-1).nan_to_num()
            nrm=step.norm(dim=-1,keepdim=True)
            step=step*torch.clamp(nrm,max=0.25)/(nrm+1e-12)
            Z=Z+step
    with torch.no_grad():
        r=resfun(Z,Vbig).nan_to_num()
    return Z,r.norm(dim=-1),Vbig
def inside_mask(P,V):
    s=torch.zeros(P.shape[0],device=dev)
    for i in range(4):
        p1=V[:,i];p2=V[:,(i+1)%4]
        cr=(p2[:,0]-p1[:,0])*(P[:,1]-p1[:,1])-(p2[:,1]-p1[:,1])*(P[:,0]-p1[:,0])
        s=s+torch.sign(cr)
    return s.abs()>3.5
def run(gen,name):
    t0=time.time()
    slots=[('A','B'),('A','C'),('A','D'),('B','A'),('B','C'),('B','D'),('C','A'),('C','B'),('C','D'),('D','A'),('D','B'),('D','C')]
    hits=[]
    pi=torch.tensor(3.14159265358979,device=dev)
    cnt=0
    for s1,s2 in itertools.combinations(slots,2):
        if s1[0]==s2[0]:continue
        for s3,s4 in itertools.combinations(slots,2):
            if s3[0]==s4[0]:continue
            cnt+=1
            if cnt>400:break
            # constraints: angle(X at s1) = angle(Y at s2); angle(X at s3) = angle(Y at s4)
            def resfun(Z,V,s1=s1,s2=s2,s3=s3,s4=s4):
                X=Z[:,:2];Y=Z[:,2:]
                r1=angat(X,V[:,idx[s1[0]]],V[:,idx[s1[1]]])-angat(Y,V[:,idx[s2[0]]],V[:,idx[s2[1]]])
                r2=angat(X,V[:,idx[s3[0]]],V[:,idx[s3[1]]])-angat(Y,V[:,idx[s4[0]]],V[:,idx[s4[1]]])
                # need 4 residuals — add: X and Y distinct roles hmm — only 2 constraints — UNDERDETERMINED
                # fix: symmetric role — X satisfies vertex angles of s1,s3; Y of s2,s4 — 4 equations:
                r3=angat(X,V[:,idx[s2[0]]],V[:,idx[s2[1]]])-angat(Y,V[:,idx[s1[0]]],V[:,idx[s1[1]]])
                r4=angat(X,V[:,idx[s4[0]]],V[:,idx[s4[1]]])-angat(Y,V[:,idx[s3[0]]],V[:,idx[s3[1]]])
                return torch.stack([r1,r2,r3,r4],-1)
            V0=gen(200,0)
            Z,rn,Vbig=solve4(V0,resfun)
            X=Z[:,:2];Y=Z[:,2:]
            conv=(rn<1e-7)&inside_mask(X,Vbig)&inside_mask(Y,Vbig)&((X-Y).norm(dim=-1)>0.01)
            nc=conv.float().sum().item()
            if nc<15:continue
            Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
            # conclusions: angle sums at X and Y simultaneously
            sx1=angat(Va,X,Vb)+angat(Vc,X,Vd)
            sy1=angat(Va,Y,Vb)+angat(Vc,Y,Vd)
            bothx=((sx1-pi).abs()<2e-3)&conv
            bothy=((sy1-pi).abs()<2e-3)&conv
            ncd=max(nc,1)
            fx=bothx.float().sum().item()/ncd;fy=bothy.float().sum().item()/ncd
            if fx>0.6 or fy>0.6:
                print('XYHIT-%s'%name,s1,s2,s3,s4,'conv',round(nc/200,2),'fx',round(fx,2),'fy',round(fy,2),flush=True)
                hits.append((name,s1,s2,s3,s4,fx,fy))
        if cnt>400:break
    print('xyscan',name,'done:',len(hits),'in',round(time.time()-t0),flush=True)
    return hits
t0=time.time()
allh=[]
allh+=run(genq,'GEN')
allh+=run(genqh,'QH')
pickle.dump(allh,open('/tmp/xyscan.pkl','wb'))
print('ALLDONE',len(allh),round(time.time()-t0),flush=True)
