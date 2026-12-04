# QUASI-HARMONIC conditional-point meta-scan: product-condition quads, general position
# constraint systems on interior X + conclusion scan — the least-mined family
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'

def gen_qh(n,seed):
    # product-condition quads: A=(0,0),B=(1,0) fixed frame hmm — need general position for scan validity
    # better: full random then bisect D along ray; convexity-filtered downstream
    g=torch.Generator(device=dev).manual_seed(seed)
    A=torch.rand(n,2,device=dev,generator=g)*0.3
    B=A+torch.rand(n,2,device=dev,generator=g)*0.5+0.4
    ang=torch.rand(n,device=dev,generator=g)*1.5+0.6
    clen=torch.rand(n,device=dev,generator=g)*0.5+0.5
    C=B+torch.stack([torch.cos(ang),-torch.sin(ang)],-1)*clen.unsqueeze(-1)*0  # hmm degenerate
    # simpler robust: pick 3 free vertices in general position, solve 4th along ray
    A=torch.zeros(n,2,device=dev)
    B=torch.zeros(n,2,device=dev);B[:,0]=1.0
    C=torch.stack([torch.rand(n,device=dev,generator=g)*0.8+0.3,torch.rand(n,device=dev,generator=g)*0.6+0.5],-1)
    base=torch.stack([torch.rand(n,device=dev,generator=g)*0.4-0.1,torch.rand(n,device=dev,generator=g)*0.5+0.5],-1)
    dirv=torch.stack([torch.full((n,),0.1,device=dev),torch.full((n,),0.05,device=dev)],-1)
    BC=torch.sqrt(((B-C)**2).sum(-1))
    def fval(t):
        D=base+dirv*t.unsqueeze(-1)
        CD=torch.sqrt(((C-D)**2).sum(-1));DA=torch.sqrt(((D-A)**2).sum(-1))
        return CD-BC*DA
    lo=torch.full((n,),-3.0,device=dev);hi=torch.full((n,),3.0,device=dev)
    flo=fval(lo)
    for _ in range(80):
        mid=(lo+hi)/2
        fm=fval(mid)
        same=(flo*fm)<=0
        hi=torch.where(same,mid,hi);lo=torch.where(same,lo,mid)
        flo=torch.where(same,flo,fm)
    D=base+dirv*((lo+hi)/2).unsqueeze(-1)
    return torch.stack([A,B,C,D],1)  # (n,4,2)

def angat(P1,V,P2):
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    return torch.acos(((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1))

def convex_mask(P):
    s=[]
    for i in range(4):
        p1,p2,p3=P[:,i],P[:,(i+1)%4],P[:,(i+2)%4]
        cr=(p2[:,0]-p1[:,0])*(p3[:,1]-p2[:,1])-(p2[:,1]-p1[:,1])*(p3[:,0]-p2[:,0])
        s.append(cr)
    S=torch.stack(s,1)
    return ((S>0).all(1)|(S<0).all(1))

def inside_mask(X,P):
    s=[]
    for i in range(4):
        p1,p2=P[:,i],P[:,(i+1)%4]
        s.append((p2[:,0]-p1[:,0])*(X[:,1]-p1[:,1])-(p2[:,1]-p1[:,1])*(X[:,0]-p1[:,0]))
    S=torch.stack(s,1)
    return (S>1e-9).all(1)|(S<-1e-9).all(1)

def slotval(X,V,slot):
    vv,oo=slot
    return angat(X,V[vv],V[oo])

def genbi(n,seed):
    # bicentric quads: cyclic on unit circle with incircle — Fuss: use tangent-length parametrization
    # simpler: generate tangential quads via tangent angles, keep those that are cyclic hmm — hard
    # alternative: parametrize bicentric by angles on unit circle satisfying incircle condition
    # bicentric iff sums of opposite tangent-direction gaps satisfy relation — use rejection-free construction:
    # vertices on unit circle; incircle exists iff a+c=b+d in side lengths — solve for tD given tA,tB,tC
    g=torch.Generator(device=dev).manual_seed(seed+500)
    ts=torch.rand(n,3,device=dev,generator=g)*6.28318
    ts,_=torch.sort(ts,dim=-1)
    tA,tB,tC=ts[:,0],ts[:,1],ts[:,2]
    def cl(u,v):
        d=(v-u).abs()%6.28318
        d=torch.minimum(d,6.28318-d)
        return 2*torch.sin(d/2)
    # need tD in (tC, tA+2pi) with cl(A,B)+cl(C,D)=cl(B,C)+cl(D,A)
    lo=tC.clone();hi=tA+6.28318
    for _ in range(60):
        mid=(lo+hi)/2
        f=cl(tA,tB)+cl(tC,mid)-cl(tB,tC)-cl(mid,tA+6.28318)
        pos=f>0
        lo=torch.where(pos,lo,mid);hi=torch.where(pos,mid,hi)
    tD=(lo+hi)/2
    def pt(t):return torch.stack([torch.cos(t),torch.sin(t)],-1)
    return torch.stack([pt(tA),pt(tB),pt(tC),pt(tD)],1)

def solve_X2(P,c1,c2):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    V={'A':A,'B':B,'C':C,'D':D}
    X=(A+B+C+D)/4
    def resid(X):
        return torch.stack([slotval(X,V,c1[0])-slotval(X,V,c1[1]),slotval(X,V,c2[0])-slotval(X,V,c2[1])],-1)
    for it in range(150):
        r=resid(X).nan_to_num()
        h=1e-6
        Xh1=X.clone();Xh1[:,0]+=h
        Xh2=X.clone();Xh2[:,1]+=h
        J=torch.stack([(resid(Xh1)-r)/h,(resid(Xh2)-r)/h],-1).nan_to_num()
        step=(-torch.linalg.pinv(J)@r.unsqueeze(-1)).squeeze(-1)
        ln=torch.sqrt((step*step).sum(-1,keepdim=True))
        step=torch.where(ln>0.2,step/ln.clamp_min(1e-12)*0.2,step)
        X=(X+step).nan_to_num()
    conv=(torch.abs(resid(X)).max(-1).values<1e-5)&inside_mask(X,P)&convex_mask(P)
    return X,conv,V

slots=[]
for v in 'ABCD':
    for o in 'ABCD':
        if o!=v:slots.append((v,o))
ceq=list(itertools.combinations(range(len(slots)),2))
cpairs=list(itertools.combinations(range(len(ceq)),2))
print('bicentric meta-scan: %d constraint pairs'%len(cpairs))
vp=list(itertools.combinations('ABCD',2))
torch.manual_seed(0)
P=genbi(1400,0)
print('convex frac: %.2f'%convex_mask(P).float().mean().item())
t0=time.time()
found=[]
for ci,(i1,i2) in enumerate(cpairs):
    c1=(slots[ceq[i1][0]],slots[ceq[i1][1]])
    c2=(slots[ceq[i2][0]],slots[ceq[i2][1]])
    X,conv,V=solve_X2(P,c1,c2)
    cf=conv.float().mean().item()
    if cf<0.3:continue
    strong=[]
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        s=angat(V[a],X,V[b])+angat(V[c],X,V[d])
        fh=(torch.abs(s-np.pi)<3e-3)&conv
        fr=fh.float().sum().item()/max(conv.float().sum().item(),1)
        if fr>0.7:strong.append((a+b,c+d,round(fr,2)))
    # also scan angle-equality conclusions ang(aXb)=ang(cXd)
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        dd=torch.abs(angat(V[a],X,V[b])-angat(V[c],X,V[d]))
        fe=((dd<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
        if fe>0.7:strong.append(('EQ'+a+b,c+d,round(fe,2)))
    if strong:
        print('BI CONSTR at-%sX%s=at-%sX%s & at-%sX%s=at-%sX%s =>'%(c1[0][0],c1[0][1],c1[1][0],c1[1][1],c2[0][0],c2[0][1],c2[1][0],c2[1][1]),strong,'conv %.2f'%cf,flush=True)
        found.append((c1,c2,strong))
    if time.time()-t0>3000:print('timeout at',ci);break
pickle.dump(found,open('/tmp/biscan3.pkl','wb'))
print('done time',time.time()-t0,'found',len(found))
