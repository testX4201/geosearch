# bisector-type constraints: angles AT X — angle(V1,X,V2)=angle(V3,X,V4) systems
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
def run(gen,name):
    t0=time.time()
    # X-angle pairs: angle pairs sharing one ray (bisector) or disjoint
    vp=[('A','B'),('A','C'),('A','D'),('B','C'),('B','D'),('C','D')]
    hits=[]
    cnt=0
    pi=torch.tensor(3.14159265358979,device=dev)
    for (a,b),(c,d) in itertools.combinations(vp,2):
        cnt+=1
        def resfun(X,V,a=a,b=b,c=c,d=d):
            aa=angat(V[:,idx[a]],X,V[:,idx[b]])
            bb=angat(V[:,idx[c]],X,V[:,idx[d]])
            return torch.stack([aa-bb,torch.zeros_like(aa)],-1)
        # single constraint — curve not point — need pairs of these: scan pairs of pairs
        if cnt>0:break
    print('pairing x-angle constraints',flush=True)
    syslist=[]
    for (a,b),(c,d) in itertools.combinations(vp,2):
        for (e,f),(g,h) in itertools.combinations(vp,2):
            if (a,b)==(e,f):continue
            syslist.append(((a,b,c,d),(e,f,g,h)))
    for si,(s1,s2) in enumerate(syslist[:500]):
        a,b,c,d=s1;e,f,g,h=s2
        def resfun(X,V,a=a,b=b,c=c,d=d,e=e,f=f,g=g,h=h):
            r1=angat(V[:,idx[a]],X,V[:,idx[b]])-angat(V[:,idx[c]],X,V[:,idx[d]])
            r2=angat(V[:,idx[e]],X,V[:,idx[f]])-angat(V[:,idx[g]],X,V[:,idx[h]])
            return torch.stack([r1,r2],-1)
        V0=gen(250,0)
        X,rn,Vbig=solve_batch(V0,resfun)
        conv=(rn<1e-7)&inside_mask(X,Vbig)
        nc=conv.float().sum().item()
        if nc<25:continue
        Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
        # conclusions: metric prods/ratios at X
        xa=(X-Va).norm(dim=-1);xb=(X-Vb).norm(dim=-1);xc=(X-Vc).norm(dim=-1);xd=(X-Vd).norm(dim=-1)
        rprod=((xa*xc-xb*xd).abs()/(xa*xd+1e-12)<2e-3)&conv
        rratio=((xa/(xb+1e-12)-xc/(xd+1e-12)).abs()<2e-3)&conv
        ncd=max(nc,1)
        f3=rprod.float().sum().item()/ncd;f4=rratio.float().sum().item()/ncd
        strong=[]
        if f3>0.7:strong.append(('prod',round(f3,2)))
        if f4>0.7:strong.append(('ratio',round(f4,2)))
        if strong:
            print('BISCAN-%s'%name,s1,s2,strong,'conv',round(nc/250,2),flush=True)
            hits.append((name,s1,s2,strong))
    print('biscan',name,'done:',len(hits),'in',round(time.time()-t0),flush=True)
    return hits
t0=time.time()
allh=[]
allh+=run(genq,'GEN')
allh+=run(genqh,'QH')
pickle.dump(allh,open('/tmp/biscan.pkl','wb'))
print('ALLDONE',len(allh),round(time.time()-t0),flush=True)
