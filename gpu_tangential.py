# tangential quadrilaterals (incircle, non-cyclic): angle-constraint scan
import torch, itertools, time, pickle
dev='cuda'
torch.set_grad_enabled(False)
idx={c:i for i,c in enumerate('ABCD')}
def angat(p,v,q):
    d1=p-v;d2=q-v
    return torch.acos(torch.clamp((d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12),-1,1))
def gentang(n,seed):
    # tangential quad: vertices from tangent lengths — incircle unit, choose 4 tangent directions
    g=torch.Generator(device=dev).manual_seed(seed+400)
    ts=torch.rand(n,4,device=dev,generator=g)*6.28318
    ts,_=torch.sort(ts,dim=-1)
    # vertices = intersections of adjacent tangents to unit circle
    def tangent_inter(t1,t2):
        # tangent lines at angles t1,t2 on unit circle
        # point form: x cos t + y sin t = 1
        c1,s1=torch.cos(t1),torch.sin(t1)
        c2,s2=torch.cos(t2),torch.sin(t2)
        det=c1*s2-c2*s1
        det=torch.where(det.abs()<1e-9,torch.ones_like(det)*1e-9,det)
        x=(s2-s1)/det
        y=(c1-c2)/det
        return torch.stack([x,y],-1)
    A=tangent_inter(ts[:,0],ts[:,1])
    B=tangent_inter(ts[:,1],ts[:,2])
    C=tangent_inter(ts[:,2],ts[:,3])
    D=tangent_inter(ts[:,3],ts[:,0]+6.28318)
    P=torch.stack([A,B,C,D],1)
    # filter degenerate: verts too far or crossing
    ok=(P.norm(dim=-1)<20).all(-1)
    return P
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
def run():
    t0=time.time()
    slots=[('A','B'),('A','C'),('A','D'),('B','A'),('B','C'),('B','D'),('C','A'),('C','B'),('C','D'),('D','A'),('D','B'),('D','C')]
    cp=list(itertools.combinations(slots,2))
    pi=torch.tensor(3.14159265358979,device=dev)
    hits=[]
    cnt=0
    for c1 in cp[:60]:
        for c2 in cp[:60]:
            if c1[0][0]==c2[0][0]:continue
            cnt+=1
            if cnt>500:break
            def resfun(X,V,c1=c1,c2=c2):
                return torch.stack([slotang(X,V,c1[0])-slotang(X,V,c1[1]),slotang(X,V,c2[0])-slotang(X,V,c2[1])],-1)
            V0=gentang(250,0)
            X,rn,Vbig=solve_batch(V0,resfun)
            conv=(rn<1e-7)&inside_mask(X,Vbig)&(Vbig.norm(dim=-1)<20).all(-1)
            nc=conv.float().sum().item()
            if nc<20:continue
            Va,Vb,Vc,Vd=Vbig[:,0],Vbig[:,1],Vbig[:,2],Vbig[:,3]
            s1=angat(Va,X,Vb)+angat(Vc,X,Vd)
            s2=angat(Va,X,Vd)+angat(Vb,X,Vc)
            ncd=max(nc,1)
            f1=(((s1-pi).abs()<2e-3)&conv).float().sum().item()/ncd
            f2=(((s2-pi).abs()<2e-3)&conv).float().sum().item()/ncd
            if f1>0.6 or f2>0.6:
                print('TANGHIT',c1,c2,'conv',round(nc/250,2),'s1',round(f1,2),'s2',round(f2,2),flush=True)
                hits.append((c1,c2,f1,f2))
        if cnt>500:break
    print('tangential scan done:',len(hits),'in',round(time.time()-t0),flush=True)
    pickle.dump(hits,open('/tmp/tangscan.pkl','wb'))
    print('ALLDONE',len(hits),flush=True)
run()
