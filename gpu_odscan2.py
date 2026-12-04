# overdetermined 3-constraint systems: solve first 2 angle constraints, measure 3rd residual
# systems where residual ~0 in family but large in general quads = existence-forcing theorems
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
def genharm(n,seed):
    # harmonic cyclic quads: unit circle, choose tA,tB,tC then solve tD for product condition
    g=torch.Generator(device=dev).manual_seed(seed+300)
    ts=torch.rand(n,3,device=dev,generator=g)*6.28318
    ts,_=torch.sort(ts,dim=-1)
    tA,tB,tC=ts[:,0],ts[:,1],ts[:,2]
    def chord(u,v):
        return 2*torch.sin(((v-u).abs()%6.28318).clamp(max=3.14159)/2)*0+2*torch.sin(((v-u).abs()/2).clamp(max=3.14159/2))
    # chord lengths
    def cl(u,v):
        d=(v-u).abs()%6.28318
        d=torch.minimum(d,6.28318-d)
        return 2*torch.sin(d/2)
    # solve tD in (tC, tA+2pi) for cl(A,B)*cl(C,D)=cl(B,C)*cl(D,A)
    lo=tC.clone();hi=tA+6.28318
    for _ in range(50):
        mid=(lo+hi)/2
        f=cl(tA,tB)*cl(tC,mid)-cl(tB,tC)*cl(mid,tA+6.28318)
        pos=f>0
        lo=torch.where(pos,lo,mid);hi=torch.where(pos,mid,hi)
    tD=(lo+hi)/2
    def pt(t):return torch.stack([torch.cos(t),torch.sin(t)],-1)
    return torch.stack([pt(tA),pt(tB),pt(tC),pt(tD)],1)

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
def run_systems(gen,name,syslist):
    out={}
    for si,(c1,c2,c3) in enumerate(syslist):
        def resfun(X,V,c1=c1,c2=c2):
            return torch.stack([slotang(X,V,c1[0])-slotang(X,V,c1[1]),slotang(X,V,c2[0])-slotang(X,V,c2[1])],-1)
        V0=gen(250,0)
        X,rn,Vbig=solve_batch(V0,resfun)
        conv=(rn<1e-7)&inside_mask(X,Vbig)
        if conv.float().sum().item()<20:
            out[si]=None
            continue
        r3=(slotang(X,Vbig,c3[0])-slotang(X,Vbig,c3[1])).abs()
        out[si]=r3[conv].mean().item()
    return out
t0=time.time()
slots=[('A','B'),('A','C'),('A','D'),('B','A'),('B','C'),('B','D'),('C','A'),('C','B'),('C','D'),('D','A'),('D','B'),('D','C')]
cp=list(itertools.combinations(slots,2))
syslist=[]
for c1 in cp[:40]:
    for c2 in cp[:40]:
        if c1==c2:continue
        for c3 in cp[:40]:
            if c3 in (c1,c2):continue
            syslist.append((c1,c2,c3))
        if len(syslist)>500:break
    if len(syslist)>500:break
print('scanning',len(syslist),'overdetermined systems',flush=True)
resgen=run_systems(genq,'GEN',syslist)
resqh=run_systems(genqh,'QH',syslist)
resharm=run_systems(genharm,'HARM',syslist)
hits=[]
for si in range(len(syslist)):
    g=resgen.get(si);q=resqh.get(si)
    if g is None or q is None:continue
    h=resharm.get(si)
    if q is not None and q<0.01 and g>0.05:
        print('OD-HIT-QH sys',si,'qh %.4f gen %.4f'%(q,g),syslist[si],flush=True)
        hits.append((si,q,g,syslist[si]))
    if h is not None and h<0.01 and g>0.05:
        print('OD-HIT-HARM sys',si,'harm %.4f gen %.4f'%(h,g),syslist[si],flush=True)
        hits.append((si,h,g,syslist[si]))
pickle.dump(hits,open('/tmp/odscan2.pkl','wb'))
print('ALLDONE',len(hits),'hits in',round(time.time()-t0),flush=True)
