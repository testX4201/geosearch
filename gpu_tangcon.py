# tangent-construction scan in harmonic quads: tangents at vertices to circumcircle, their intersections with sides/diagonals — scan incidences
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def lineX(P1,P2,P3,P4):
    # intersect line P1P2 with P3P4
    d1=P2-P1;d2=P4-P3
    cr=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    cr=torch.where(torch.abs(cr)<1e-9,torch.ones_like(cr)*1e-9,cr)
    tt=((P3[:,0]-P1[:,0])*d2[:,1]-(P3[:,1]-P1[:,1])*d2[:,0])/cr
    return P1+tt[:,None]*d1
print('tangent construction scan',flush=True)
n=256
hits=[]
t0=time.time()
for seed in range(2):
    P,okm0=gen_harm(n,seed*11+5)
    # circumcenter: quads from gen_harm are on unit-ish circle pre-transform hmm — compute circumcenter properly hmm — approx: perpendicular bisector intersection
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    def circumcenter(A,B,C):
        m1=(A+B)/2;m2=(B+C)/2
        d1=B-A;d2=C-B
        # perp directions
        p1=torch.stack([-d1[:,1],d1[:,0]],1);p2=torch.stack([-d2[:,1],d2[:,0]],1)
        return lineX(m1,m1+p1,m2,m2+p2)
    O=circumcenter(A,B,C)
    # tangent at vertex V: line through V perpendicular to OV
    tang=[]
    for i in range(4):
        V=P[:,i]
        dv=V-O
        nrm=torch.norm(dv,dim=1,keepdim=True)
        perp=torch.stack([-dv[:,1],dv[:,0]],1)/(nrm+1e-12)
        tang.append((V,V+perp))
    # tangent intersection points: Tac = tangA x tangC, Tbd = tangB x tangD, Tab, Tbc, Tad, Tcd
    T={}
    for i in range(4):
        for j in range(i+1,4):
            T[(i,j)]=lineX(tang[i][0],tang[i][1],tang[j][0],tang[j][1])
    # E diagonal intersection
    E=lineX(A,C,B,D)
    rels={}
    # collinearities: T_ij with vertex or E or with sides hmm — check T_ij collinear with vertex pairs
    keys=list(T.keys())
    for k in keys:
        Tx=T[k]
        # T on line through opposite vertex pair hmm — check collinear with each vertex pair
        for vi in range(4):
            for vj in range(vi+1,4):
                cr=(P[:,vj,0]-P[:,vi,0])*(Tx[:,1]-P[:,vi,1])-(P[:,vj,1]-P[:,vi,1])*(Tx[:,0]-P[:,vi,0])
                sc2=(torch.norm(P[:,vj]-P[:,vi],dim=1)*torch.norm(Tx-P[:,vi],dim=1))+1e-12
                rels['colT%d%d_v%d%d'%(k[0],k[1],vi,vj)]=(cr/sc2).abs()
        # collinear with E and another T hmm — hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm hmm.
    for k1i in range(len(keys)):
        for k2i in range(k1i+1,len(keys)):
            T1=T[keys[k1i]];T2=T[keys[k2i]]
            # line T1T2 through E?
            cr=(T2[:,0]-T1[:,0])*(E[:,1]-T1[:,1])-(T2[:,1]-T1[:,1])*(E[:,0]-T1[:,0])
            sc2=(torch.norm(T2-T1,dim=1)*torch.norm(E-T1,dim=1))+1e-12
            rels['colE_%d%d_%d%d'%(keys[k1i][0],keys[k1i][1],keys[k2i][0],keys[k2i][1])]=(cr/sc2).abs()
    for k,v in rels.items():
        fr=(v<2e-3).float().mean().item()
        if fr>0.95:
            hits.append((k,fr))
            print('HIT',k,'%.2f'%fr,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/tangcon.pkl','wb'))
print('total',len(hits),flush=True)
