import torch, itertools, time, pickle
dev='cuda'
torch.set_grad_enabled(False)
idx={c:i for i,c in enumerate('ABCD')}
def angat(p,v,q):
    d1=p-v;d2=q-v
    return torch.acos(torch.clamp((d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12),-1,1))
def edist(P,i,j):return (P[:,idx[i]]-P[:,idx[j]]).norm(dim=-1)
def genq(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed)
    P=torch.rand(n,4,2,device=dev,generator=g)*2-0.5
    cen=P.mean(1,keepdim=True)
    ang=torch.atan2(P[:,:,1]-cen[:,:,1],P[:,:,0]-cen[:,:,0])
    order=ang.argsort(1)
    return torch.gather(P,1,order.unsqueeze(-1).expand(-1,-1,2))
def genorth(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+100)
    a=torch.rand(n,device=dev,generator=g)*1.5+0.3
    c=torch.rand(n,device=dev,generator=g)*1.5+0.3
    b=torch.rand(n,device=dev,generator=g)*1.5+0.3
    d=torch.rand(n,device=dev,generator=g)*1.5+0.3
    z=torch.zeros_like(a)
    A=torch.stack([a,z],-1);C=torch.stack([-c,z],-1)
    B=torch.stack([z,b],-1);D=torch.stack([z,-d],-1)
    th=torch.rand(n,device=dev,generator=g)*6.28
    ct,st=torch.cos(th),torch.sin(th)
    def rot(P):return torch.stack([P[:,0]*ct-P[:,1]*st,P[:,0]*st+P[:,1]*ct],-1)
    return torch.stack([rot(A),rot(B),rot(C),rot(D)],1)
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
def run_family(gen,name,nseeds=3):
    t0=time.time()
    vps=[('A','B'),('A','C'),('A','D'),('B','C'),('B','D'),('C','D')]
    tgts=[(('A','B'),('C','D')),(('B','C'),('D','A')),(('A','C'),('B','D')),(('A','B'),('B','C')),(('B','C'),('C','D')),(('A','B'),('A','D'))]
    hits=[]
    cnt=0
    pi=torch.tensor(3.14159265358979,device=dev)
    for (v1,v2),(v3,v4) in itertools.combinations(vps,2):
        if len({v1,v2,v3,v4})<4:continue
        for t1 in tgts:
            for t2 in tgts:
                cnt+=1
                def resfun(X,V,v1=v1,v2=v2,v3=v3,v4=v4,t1=t1,t2=t2):
                    xa=(X-V[:,idx[v1]]).norm(dim=-1);xb=(X-V[:,idx[v2]]).norm(dim=-1)
                    xc=(X-V[:,idx[v3]]).norm(dim=-1);xd=(X-V[:,idx[v4]]).norm(dim=-1)
                    r1=edist(V,t1[0][0],t1[0][1])/edist(V,t1[1][0],t1[1][1])
                    r2=edist(V,t2[0][0],t2[0][1])/edist(V,t2[1][0],t2[1][1])
                    return torch.stack([xa/(xb+1e-12)-r1,xc/(xd+1e-12)-r2],-1)
                per=[]
                for seed in range(nseeds):
                    V0=gen(300,seed)
                    X,rn,Vbig=solve_batch(V0,resfun)
                    conv=(rn<1e-7)&inside_mask(X,Vbig)
                    per.append((X,conv,Vbig))
                fc=sum(c.float().mean().item() for _,c,_ in per)/nseeds
                if fc<0.15:continue
                best1=best2=0
                for X,conv,Vbig in per:
                    Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
                    s1=angat(Va,X,Vb)+angat(Vc,X,Vd)
                    s2=angat(Va,X,Vd)+angat(Vb,X,Vc)
                    nc=max(conv.float().sum().item(),1)
                    best1=max(best1,(((s1-pi).abs()<2e-3)&conv).float().sum().item()/nc)
                    best2=max(best2,(((s2-pi).abs()<2e-3)&conv).float().sum().item()/nc)
                if best1>0.6 or best2>0.6:
                    print('HIT-%s'%name,v1,v2,v3,v4,'t',t1,t2,'conv',round(fc,2),'s1',round(best1,2),'s2',round(best2,2),flush=True)
                    hits.append((name,v1,v2,v3,v4,t1,t2,fc,best1,best2))
    print('family',name,'done:',len(hits),'hits,',cnt,'systems in',round(time.time()-t0),'s',flush=True)
    return hits
t0=time.time()
allhits=[]
allhits+=run_family(genq,'GEN')
allhits+=run_family(genorth,'ORTHO')
allhits+=run_family(genqh,'QH')
pickle.dump(allhits,open('/tmp/mixedscan3.pkl','wb'))
print('ALL DONE',len(allhits),'in',round(time.time()-t0),'s',flush=True)
