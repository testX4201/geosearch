# tangent construction scan: harmonic quad, tangents at vertices, constructed intersections, scan exact angle incidences among constructed points
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def tangent_pt(Pv,center):
    # tangent at vertex: perpendicular to radius — line thru vertex perp to (vertex-center)
    pass
def construct(P):
    # circumcenter per instance
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    # solve circumcenter vectorized
    def cc(P1,P2,P3):
        d=2*(P1[:,0]*(P2[:,1]-P3[:,1])+P2[:,0]*(P3[:,1]-P1[:,1])+P3[:,0]*(P1[:,1]-P2[:,1]))
        ux=((P1[:,0]**2+P1[:,1]**2)*(P2[:,1]-P3[:,1])+(P2[:,0]**2+P2[:,1]**2)*(P3[:,1]-P1[:,1])+(P3[:,0]**2+P3[:,1]**2)*(P1[:,1]-P2[:,1]))/d
        uy=((P1[:,0]**2+P1[:,1]**2)*(P3[:,0]-P2[:,0])+(P2[:,0]**2+P2[:,1]**2)*(P1[:,0]-P3[:,0])+(P3[:,0]**2+P3[:,1]**2)*(P2[:,0]-P1[:,0]))/d
        return torch.stack([ux,uy],1)
    O=cc(A,B,C)
    def tang(Vv):
        # tangent line at vertex V: direction perpendicular to OV — represent as point + dir
        r=Vv-O
        d=torch.stack([-r[:,1],r[:,0]],1)
        return Vv,d
    def inter(P1,d1,P2,d2):
        # intersection of lines
        cr=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
        cr=torch.where(torch.abs(cr)<1e-9,torch.ones_like(cr)*1e-9,cr)
        t=((P2[:,0]-P1[:,0])*d2[:,1]-(P2[:,1]-P1[:,1])*d2[:,0])/cr
        return P1+t[:,None]*d1
    tA,tAd=tang(A);tB,tBd=tang(B);tC,tCd=tang(C);tD,tDd=tang(D)
    Tab=inter(tA,tAd,tB,tBd)  # tangent intersection A,B
    Tbc=inter(tB,tBd,tC,tCd)
    Tcd=inter(tC,tCd,tD,tDd)
    Tda=inter(tD,tDd,tA,tAd)
    Tac=inter(tA,tAd,tC,tCd)  # opposite tangents — classical: on diagonal BD
    Tbd=inter(tB,tBd,tD,tDd)
    return dict(O=O,Tab=Tab,Tbc=Tbc,Tcd=Tcd,Tda=Tda,Tac=Tac,Tbd=Tbd)
def angP(P,X,a,b):
    U=P[:,a]-X;W=P[:,b]-X
    cosv=(U*W).sum(1)/(torch.norm(U,dim=1)*torch.norm(W,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('tangent construction scan',flush=True)
n=512
hits=[]
t0=time.time()
for seed in range(6):
    P,okm0=gen_harm(n,seed*13+7)
    K=construct(P)
    pts=[P[:,0],P[:,1],P[:,2],P[:,3],K['Tab'],K['Tbc'],K['Tcd'],K['Tda'],K['Tac'],K['Tbd']]
    names=['A','B','C','D','Tab','Tbc','Tcd','Tda','Tac','Tbd']
    # scan: triples (X-source, a, b) where X is a constructed point, a,b vertices hmm — measure angle sums/perp relations among constructed points — simplest productive: collinearity of triples among 10 points beyond known ones
    import itertools
    for i,j,k in itertools.combinations(range(10),3):
        Pi,Pj,Pk=pts[i],pts[j],pts[k]
        cr=(Pj[:,0]-Pi[:,0])*(Pk[:,1]-Pi[:,1])-(Pj[:,1]-Pi[:,1])*(Pk[:,0]-Pi[:,0])
        scale=(torch.norm(Pj-Pi,dim=1)*torch.norm(Pk-Pi,dim=1))+1e-12
        s=(cr/scale).abs()
        fr=(s<2e-3).float().mean().item()
        if fr>0.95:
            key=tuple(sorted([names[i],names[j],names[k]]))
            # skip known classical collinearities hmm — record all, filter later
            hits.append((names[i],names[j],names[k],fr))
print('raw collinearity hits:',len(hits),flush=True)
for h in hits[:30]:print(h,flush=True)
pickle.dump(hits,open('/tmp/tscan.pkl','wb'))
print('done',time.time()-t0,flush=True)
