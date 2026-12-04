# depth-2: X from angle constraints, Y=reflection/projection of X in sides/diagonals, scan relations at Y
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
def slotang(X,V,s):
    return angat(X,V[:,idx[s[0]]],V[:,idx[s[1]]])
def reflect(Pt,L1,L2):
    d=L2-L1
    dn=d/(d.norm(dim=-1,keepdim=True)+1e-12)
    t=((Pt-L1)*dn).sum(-1,keepdim=True)
    proj=L1+t*dn
    return 2*proj-Pt
def run(gen,name):
    t0=time.time()
    slots=[('A','B'),('A','C'),('A','D'),('B','A'),('B','C'),('B','D'),('C','A'),('C','B'),('C','D'),('D','A'),('D','B'),('D','C')]
    cp=list(itertools.combinations(slots,2))
    hits=[]
    cnt=0
    for c1 in cp[:50]:
        for c2 in cp[:50]:
            if c1[0][0]==c2[0][0]:continue
            cnt+=1
            if cnt>300:break
            def resfun(X,V,c1=c1,c2=c2):
                return torch.stack([slotang(X,V,c1[0])-slotang(X,V,c1[1]),slotang(X,V,c2[0])-slotang(X,V,c2[1])],-1)
            V0=gen(250,0)
            X,rn,Vbig=solve_batch(V0,resfun)
            conv=(rn<1e-7)&inside_mask(X,Vbig)
            nc=conv.float().sum().item()
            if nc<20:continue
            Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
            # Y = reflection of X in diagonal AC; Z = reflection in BD
            Y=reflect(X,Va,Vc);Z=reflect(X,Vb,Vd)
            # conclusions: Y/Z/Z-line through vertices, collinear with diagonal intersection, concyclic with vertices
            def collinear(P1,P2,P3):
                return ((P2-P1)[:,0]*(P3-P1)[:,1]-(P2-P1)[:,1]*(P3-P1)[:,0]).abs()
            scale=(Vbig.max(dim=1).values-Vbig.min(dim=1).values).norm(dim=-1)+1e-9
            ncd=max(nc,1)
            res=[]
            # test: Y,Z,B collinear / Y,Z,D collinear / Y on circle hmm — test collinearities with vertex pairs
            for label,P in [('Y',Y),('Z',Z)]:
                for v1,v2,nm in [(Va,Vb,'AB'),(Vc,Vd,'CD'),(Va,Vd,'AD'),(Vb,Vc,'BC')]:
                    cl=(collinear(P,v1,v2)/scale<2e-3)&conv
                    fr=cl.float().sum().item()/ncd
                    if fr>0.7:res.append((label+'coll'+nm,round(fr,2)))
            # test Y,Z,X collinear trivial — skip; test X,Y,Mmid collinear with midpoint of AC
            if res:
                print('D2HIT-%s'%name,c1,c2,res,'conv',round(nc/250,2),flush=True)
                hits.append((name,c1,c2,res))
        if cnt>300:break
    print('depth2',name,'done:',len(hits),'in',round(time.time()-t0),flush=True)
    return hits
t0=time.time()
allh=[]
allh+=run(genq,'GEN')
allh+=run(genqh,'QH')
pickle.dump(allh,open('/tmp/depth2.pkl','wb'))
print('ALLDONE',len(allh),round(time.time()-t0),flush=True)
