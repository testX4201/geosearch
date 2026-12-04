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
def edist(P,i,j):return (P[:,idx[i]]-P[:,idx[j]]).norm(dim=-1)
def solve_batch(Vp,resfun,niter=200):
    n=Vp.shape[0]
    X=torch.cat([Vp.mean(1),Vp.mean(1)+0.15,Vp.mean(1)-0.15],0)
    Vbig=torch.cat([Vp]*3,0)
    X=X.clone()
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
    X=X.detach()
    with torch.no_grad():
        r=resfun(X,Vbig).nan_to_num()
    return X.detach(),r.norm(dim=-1),Vbig
def inside_mask(X,V):
    s=torch.zeros(X.shape[0],device=dev)
    for i in range(4):
        p1=V[:,i];p2=V[:,(i+1)%4]
        cr=(p2[:,0]-p1[:,0])*(X[:,1]-p1[:,1])-(p2[:,1]-p1[:,1])*(X[:,0]-p1[:,0])
        s=s+torch.sign(cr)
    return s.abs()>3.5
def main():
    t0=time.time()
    n=300
    V0=genq(n,0)
    vps=[('A','B'),('A','C'),('A','D'),('B','C'),('B','D'),('C','D')]
    tgts=[(('A','B'),('C','D')),(('B','C'),('D','A')),(('A','C'),('B','D'))]
    vp=[('A','B'),('C','D'),('A','D'),('B','C')]
    out=[]
    cnt=0
    for (v1,v2),(v3,v4) in itertools.combinations(vps,2):
        if len({v1,v2,v3,v4})<4:continue
        for t1 in tgts:
            for t2 in tgts:
                cnt+=1
                if cnt>48:break
                def resfun(X,V,v1=v1,v2=v2,v3=v3,v4=v4,t1=t1,t2=t2):
                    xa=(X-V[:,idx[v1]]).norm(dim=-1);xb=(X-V[:,idx[v2]]).norm(dim=-1)
                    xc=(X-V[:,idx[v3]]).norm(dim=-1);xd=(X-V[:,idx[v4]]).norm(dim=-1)
                    r1=edist(V,t1[0][0],t1[0][1])/edist(V,t1[1][0],t1[1][1])
                    r2=edist(V,t2[0][0],t2[0][1])/edist(V,t2[1][0],t2[1][1])
                    return torch.stack([xa/(xb+1e-12)-r1,xc/(xd+1e-12)-r2],-1)
                X,rn,Vbig=solve_batch(V0,resfun)
                conv=(rn<1e-7)&inside_mask(X,Vbig)
                fc=conv.float().mean().item()
                if fc<0.15:continue
                # conclusions: angle sums at X
                Va,Vb,Vc,Vd=Vbig[:,idx['A']],Vbig[:,idx['B']],Vbig[:,idx['C']],Vbig[:,idx['D']]
                s1=angat(Va,X,Vb)+angat(Vc,X,Vd)
                s2=angat(Va,X,Vd)+angat(Vb,X,Vc)
                pi=torch.tensor(3.14159265358979,device=dev)
                f1=((s1-pi).abs()<2e-3)&conv
                f2=((s2-pi).abs()<2e-3)&conv
                fr1=f1.float().sum().item()/max(conv.float().sum().item(),1)
                fr2=f2.float().sum().item()/max(conv.float().sum().item(),1)
                if fr1>0.6 or fr2>0.6:
                    print('HIT',v1,v2,v3,v4,'tgts',t1,t2,'conv',round(fc,2),'s1',round(fr1,2),'s2',round(fr2,2),flush=True)
                    out.append((v1,v2,v3,v4,t1,t2,fc,fr1,fr2))
            if cnt>48:break
        if cnt>48:break
    pickle.dump(out,open('/tmp/mixedscan.pkl','wb'))
    print('done',len(out),'hits in',round(time.time()-t0),'s',flush=True)
main()
