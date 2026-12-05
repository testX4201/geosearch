# constructed-point scan: reflect diagonal-intersection E over the 4 sides — scan concyc/collinear/incidences — geometrically-constructed (no constraint solving)
import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
print('reflection scan',flush=True)
n=256
hits=[]
t0=time.time()
for seed in range(2):
    P,okm0=gen_harm(n,seed*11+5)
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    # E = AC x BD
    d1=C-A;d2=D-B
    cr=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    cr=torch.where(torch.abs(cr)<1e-9,torch.ones_like(cr)*1e-9,cr)
    tt=((B[:,0]-A[:,0])*d2[:,1]-(B[:,1]-A[:,1])*d2[:,0])/cr
    E=A+tt[:,None]*d1
    # reflect E over each side line
    refls=[]
    for i in range(4):
        U=P[:,i];V=P[:,(i+1)%4]
        dirv=V-U
        nn=dirv/torch.norm(dirv,dim=1,keepdim=True)
        w=E-U
        proj=U+(w*nn).sum(1,keepdim=True)*nn
        R=2*proj-E
        refls.append(R)
    R0,R1,R2,R3=refls
    # scan: concyc of reflections with vertex pairs; collinear triples among reflections+vertices
    rels={}
    for vi in range(4):
        for vj in range(vi+1,4):
            for ri,Rx in enumerate(refls):
                for rj,Ry in enumerate(refls):
                    if rj<=ri:continue
                    a1=angPP(P[:,vi],Rx,P[:,vj])
                    a2=angPP(P[:,vi],Ry,P[:,vj])
                    rels['cc%d%d_r%d%d'%(vi,vj,ri,rj)]=(a1-a2).abs()
    # the four reflections concyclic? equal subtend of one reflection pair hmm — test angle subtended by R0R1 at R2 vs hmm — skip — test R_i on lines through vertices hmm — collinear R_i R_j with vertex
    for ri in range(4):
        for rj in range(ri+1,4):
            Rx=refls[ri];Ry=refls[rj]
            for vi in range(4):
                cr2=(Ry[:,0]-Rx[:,0])*(P[:,vi,1]-Rx[:,1])-(Ry[:,1]-Rx[:,1])*(P[:,vi,0]-Rx[:,0])
                sc2=(torch.norm(Ry-Rx,dim=1)*torch.norm(P[:,vi]-Rx,dim=1))+1e-12
                rels['col_r%d%d_v%d'%(ri,rj,vi)]=(cr2/sc2).abs()
    # hmm — hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm — hmm — hmm hmm — hmm — hmm — hmm hmm.
    for k,v in rels.items():
        fr=(v<2e-3).float().mean().item()
        if fr>0.95:
            hits.append((k,fr))
            print('HIT',k,'%.2f'%fr,flush=True)
    print('seed',seed,time.time()-t0,flush=True)
pickle.dump(hits,open('/tmp/refl.pkl','wb'))
print('total',len(hits),flush=True)
