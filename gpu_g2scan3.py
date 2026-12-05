import torch,time,pickle
dev='cuda'
# G2: single interior X, ONE angle equality + ONE ratio constraint — breaks AA forcing.
# angle slots: angle at vertex vv between X and vertex oo. ratio slots: pairs of X-distances or side-distance ratios.
torch.manual_seed(0)
def gen_od(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+300)
    d=torch.rand(n,4,device=dev,generator=g)*0.8+0.2
    ang=torch.rand(n,device=dev,generator=g)*6.28318
    A=torch.stack([d[:,0],torch.zeros(n,device=dev)],-1)
    C=torch.stack([-d[:,2],torch.zeros(n,device=dev)],-1)
    B=torch.stack([torch.zeros(n,device=dev),d[:,1]],-1)
    D=torch.stack([torch.zeros(n,device=dev),-d[:,3]],-1)
    ca=torch.cos(ang);sa=torch.sin(ang)
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],-1)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return torch.stack([rot(A)+tr,rot(B)+tr,rot(C)+tr,rot(D)+tr],1)
VKEY='ABCD'
def angs(X,V):
    # X n,2 ; V dict letter->n,2 ; returns dict of all 12 directed-vertex angles angle(X,Vv,Vo) at Vv
    out={}
    for vv in VKEY:
        for oo in VKEY:
            if oo==vv:continue
            d1=X-V[vv];d2=V[oo]-V[vv]
            cos=(d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12)
            out[(vv,oo)]=torch.acos(cos.clamp(-1,1))
    return out
def dists(X,V):
    return {k:(X-V[k]).norm(dim=-1) for k in VKEY}
def sides(V):
    out={}
    for i,k1 in enumerate(VKEY):
        k2=VKEY[(i+1)%4]
        out[k1+k2]=(V[k1]-V[k2]).norm(dim=-1)
    return out
def solve_mixed(P,angc,ratc,iters=150):
    # angc: ((v1,o1),(v2,o2)) angle equality; ratc: (num_pair,den_pair) XA/XC style or ('AB','CD') side-fixed hmm
    n=P.shape[0]
    V={k:P[:,i] for i,k in enumerate(VKEY)}
    X=(P.mean(1)).clone()
    X=X+torch.randn_like(X)*0.05
    for it in range(iters):
        A=angs(X,V)
        r1=A[angc[0]]-A[angc[1]]
        D=dists(X,X) if False else None
        dd={k:(X-V[k]).norm(dim=-1)+1e-12 for k in VKEY}
        r2=dd[ratc[0]]/dd[ratc[1]]-ratc[2]  # ratio minus target value per-instance
        R=torch.stack([r1,r2],-1)
        # numeric jacobian batched
        J=torch.zeros(n,2,2,device=dev)
        eps=1e-5
        for j in range(2):
            Xp=X.clone();Xp[:,j]+=eps
            Ap=angs(Xp,V)
            r1p=Ap[angc[0]]-Ap[angc[1]]
            ddp={k:(Xp-V[k]).norm(dim=-1)+1e-12 for k in VKEY}
            r2p=ddp[ratc[0]]/ddp[ratc[1]]-ratc[2]
            J[:,0,j]=(r1p-r1)/eps
            J[:,1,j]=(r2p-r2)/eps
        try:
            step=torch.linalg.solve(J,R.unsqueeze(-1)).squeeze(-1)
        except Exception:
            break
        nrm=step.norm(dim=-1,keepdim=True).clamp(max=0.15)
        step=step*(nrm/(step.norm(dim=-1,keepdim=True)+1e-12))
        X=X-step
    A=angs(X,V)
    r1=A[angc[0]]-A[angc[1]]
    dd={k:(X-V[k]).norm(dim=-1)+1e-12 for k in VKEY}
    r2=dd[ratc[0]]/dd[ratc[1]]-ratc[2]
    res=torch.stack([r1.abs(),r2.abs()],-1).max(-1).values
    # inside test
    inside=torch.ones(n,dtype=torch.bool,device=dev)
    for i in range(4):
        Pp=P[:,i];Q=P[:,(i+1)%4]
        cr=(Q[:,0]-Pp[:,0])*(X[:,1]-Pp[:,1])-(Q[:,1]-Pp[:,1])*(X[:,0]-Pp[:,0])
        inside &= (cr<0) | (cr>0)
        # signed consistency checked loosely — refined in fp64
    conv=(res<1e-4)
    return X,conv,V,res
# scan grid: angle constraint pairs x ratio pairs x ratio target rules
angpairs=[]
verts='ABCD'
for v1 in verts:
    for o1 in verts:
        if o1==v1:continue
        for v2 in verts:
            for o2 in verts:
                if o2==v2:continue
                angpairs.append(((v1,o1),(v2,o2)))
ratios=[]
for p1 in verts:
    for p2 in verts:
        if p1!=p2:ratios.append((p1,p2))
hits=[]
t0=time.time()
import itertools
count=0
for seed in range(10):
    P=gen_od(1024,seed*7+1)
    for angc in angpairs[:90]:
        for rp in ratios:
            # SAS auto-kill: ratio endpoints aligning with angle-adjacent segments
            a1,a2=angc
            adj={(a1[0],a2[0]),(a2[0],a1[0])}
            if (rp in adj):continue
            # target ratio = 1.0 only (XA=XB style equidistant) — simplest
            Vv={k:P[:,i] for i,k in enumerate(VKEY)}
            ss=sides(Vv)
            sidepair=[('AB','CD'),('BC','DA'),('AB','BC'),('CD','DA')]
            sp=sidepair[(hash(rp)%4)]
            tgt=ss[sp[0]]/(ss[sp[1]]+1e-12)
            rc=(rp[0],rp[1],tgt)
            X,conv,V,res=solve_mixed(P,angc,rc,iters=60)
            cv=conv.float().mean().item()
            if cv<0.02:continue
            # measure conclusions on converged
            idx=torch.nonzero(conv).flatten()
            if len(idx)<5:continue
            A=angs(X,V)
            import math
            pi=math.pi
            # key conclusions: supplementary pairs of X-angles
            def ang_at_X(p1,p2):
                d1=V[p1]-X;d2=V[p2]-X
                cos=(d1*d2).sum(-1)/(d1.norm(dim=-1)*d2.norm(dim=-1)+1e-12)
                return torch.acos(cos.clamp(-1,1))
            s1=(ang_at_X('A','B')+ang_at_X('C','D')-pi).abs()
            s2=(ang_at_X('A','D')+ang_at_X('B','C')-pi).abs()
            m1=(s1[idx]<1e-3).float().mean().item()
            m2=(s2[idx]<1e-3).float().mean().item()
            dd2={k:(X-V[k]).norm(dim=-1) for k in 'ABCD'}
            pw=(dd2['A']*dd2['C']-dd2['B']*dd2['D']).abs()/(dd2['A']*dd2['C']+1e-9)
            m3=(pw[idx]<1e-3).float().mean().item()
            if m1>0.6 or m2>0.6 or m3>0.6:
                hits.append((angc,rp,cv,m1,m2,m3,seed))
                print('HIT',angc,rp,'cv',round(cv,2),'s1',round(m1,2),'s2',round(m2,2),'pw',round(m3,2),flush=True)
    print('seed',seed,'done',time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/g2scan.pkl','wb'))
print('total hits',len(hits))
