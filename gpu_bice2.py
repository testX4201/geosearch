# bicentric scan: angle-system points X,Y tested for INCIRCLE incidences:
# (a) X,Y,I collinear (I=incenter); (b) line XY tangent to incircle; (c) XI/YI or XI=X? relations; (d) X on contact chord
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def resid_da(P,X,eq1,eq2):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
    return torch.stack([r1,r2],1)
def solveda(P,sys,iters=70):
    X=P.mean(1).clone()
    for it in range(iters):
        r=resid_da(P,X,*sys)
        eps=1e-5
        J=torch.zeros(P.shape[0],2,2,device=dev)
        for j,e in enumerate([torch.tensor([eps,0.0],device=dev),torch.tensor([0.0,eps],device=dev)]):
            J[:,:,j]=(resid_da(P,X+e,*sys)-r)/eps
        try: step=torch.linalg.solve(J,r)
        except Exception: break
        nrm=torch.norm(step,dim=1,keepdim=True)
        scale=torch.clamp(nrm,max=0.15)/(nrm+1e-12)
        X=X-step*scale
        if torch.max(torch.abs(r))<1e-4:break
    conv=torch.max(torch.abs(resid_da(P,X,*sys)),dim=1).values<1e-3
    return X,conv
def gen_bice(n,seed):
    # bicentric: cyclic + tangential. parametrize by tangent lengths hmm — use angles a,b with constraint
    # construction: incircle unit at origin, tangent lines at angles — vertices = intersections, then require concyclic hmm — hard inverse.
    # simpler: use arcs param for cyclic, then enforce tangential condition AB+CD=BC+DA numerically by rejection/newton on arc c like harmonic gen
    g=torch.Generator(device=dev).manual_seed(seed+77)
    out=[]
    while len(out)<n:
        ab=torch.rand(3,device=dev)*3.4+0.9
        a,b,c=ab[0].item(),ab[1].item(),ab[2].item()
        # cyclic on unit circle arcs a,b,c,d; side lengths = 2 sin(arc/2); tangential iff sum alt sides equal: sin(a/2)+sin(c/2)=sin(b/2)+sin(d/2)
        cc=c
        for it in range(80):
            dd=2*3.141592653589793-a-b-cc
            f=torch.sin(torch.tensor(a/2))+torch.sin(torch.tensor(cc/2))-torch.sin(torch.tensor(b/2))-torch.sin(torch.tensor(dd/2))
            df=0.5*torch.cos(torch.tensor(cc/2))+0.5*torch.cos(torch.tensor(dd/2))
            if abs(df.item())<1e-9: break
            cc=(cc-f.item()/df.item())
        dd=2*3.141592653589793-a-b-cc
        if dd<0.5 or cc<0.5 or dd>4.8 or cc>4.8: continue
        th=0.0;pts=[]
        for arc in [a,b,cc,dd]:
            pts.append(torch.tensor([torch.cos(torch.tensor(th)).item(),torch.sin(torch.tensor(th)).item()]))
            th+=arc
        out.append(torch.stack(pts))
        if len(out)>=n: break
    return torch.stack(out).to(dev)
def incenter(P):
    # incircle of tangential polygon: center = weighted by side lengths hmm — for tangential poly the incenter is intersection of angle bisectors; approximate via weighted vertices? use Newton hmm — instead: incenter = intersection of bisectors at A and C
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    def bisectdir(V,P1,P2):
        u=P1-V;w=P2-V
        u=u/(torch.norm(u,dim=1,keepdim=True)+1e-12);w=w/(torch.norm(w,dim=1,keepdim=True)+1e-12)
        return u+w
    dA=bisectdir(A,B,D);dC=bisectdir(C,B,D)
    x1,y1=A[:,0],A[:,1];dx1,dy1=dA[:,0],dA[:,1]
    x3,y3=C[:,0],C[:,1];dx3,dy3=dC[:,0],dC[:,1]
    den=dx1*(-dy3)-dy1*(-dx3)+1e-12
    t=((x3-x1)*(-dy3)-(y3-y1)*(-dx3))/den
    return torch.stack([x1+t*dx1,y1+t*dy1],1)
def inradius(P,I):
    # dist from I to line AB
    A,B=P[:,0],P[:,1]
    v=B-A
    return torch.abs(v[:,0]*(A[:,1]-I[:,1])-(A[:,0]-I[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
def dpl(X,A,B):
    v=B-A
    return torch.abs((v[:,0]*(A[:,1]-X[:,1])-(A[:,0]-X[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12))
print('bice2 scan',flush=True)
random.seed(41)
CONS=[]
for v in range(4):
    for w in range(4):
        if v==w:continue
        for o1 in range(4):
            if o1==v:continue
            for o2 in range(4):
                if o2==w:continue
                CONS.append(((v,o1),(w,o2)))
random.shuffle(CONS)
CONS=CONS[:48]
SYSP=[]
while len(SYSP)<36:
    c1=random.choice(CONS);c2=random.choice(CONS)
    if c1==c2:continue
    SYSP.append((c1,c2))
n=256
P=gen_bice(n,5)
I=incenter(P);r=inradius(P,I)
sols=[]
for sys in SYSP:
    X,conv=solveda(P,sys)
    okm=conv&inside_mask(P,X)
    sols.append((X,okm,sys))
hits=[]
t0=time.time()
# single-system: X,I,? collinear with vertices; XI relative r
for i in range(len(SYSP)):
    Xi,oi,s1=sols[i]
    if oi.sum()<n//3:continue
    Xa=Xi[oi];Pv=P[oi];Iv=I[oi];rv=r[oi]
    di=torch.norm(Xa-Iv,dim=1)
    # X on incircle?
    fr=((di-rv).abs()<2e-3).float().mean().item()
    if fr>0.9: hits.append((s1,'Xonincircle',fr));print('HIT Xonincircle','%.2f'%fr,s1,flush=True)
# pairs: X,Y,I collinear; XY tangent to incircle
for i in range(len(SYSP)):
    for j in range(i+1,len(SYSP)):
        Xi,oi,s1=sols[i];Xj,oj,s2=sols[j]
        okm=oi&oj
        if okm.sum()<n//3:continue
        Xa=Xi[okm];Xb=Xj[okm];Pv=P[okm];Iv=I[okm];rv=r[okm]
        dd=torch.norm(Xa-Xb,dim=1)
        if (dd<1e-3).float().mean().item()>0.5:continue
        # collinear with I
        v=Xb-Xa
        cr=torch.abs(v[:,0]*(Xa[:,1]-Iv[:,1])-(Xa[:,0]-Iv[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
        fr=(cr<2e-3).float().mean().item()
        if fr>0.95: hits.append((s1,s2,'XYIcoll',fr));print('HIT XYIcoll','%.2f'%fr,s1,s2,flush=True)
        # XY tangent to incircle: dist from I to line XY equals r
        dd2=dpl(Iv,Xa,Xb)
        fr2=((dd2-rv).abs()<2e-3).float().mean().item()
        if fr2>0.95: hits.append((s1,s2,'XYtangincircle',fr2));print('HIT XYtang','%.2f'%fr2,s1,s2,flush=True)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('/tmp/bice2.pkl','wb'))
