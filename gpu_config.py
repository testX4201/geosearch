# pure-config scan: harmonic quads, no universal point X. Objects: vertices, E (diag intersection),
# T_ac (tangents at A,C meet), T_bd, side midpoints, diag midpoints, circumcenter O.
# test collinear triples / concyc quadruples across the object cloud. fp32 scan for speed.
import torch, pickle, time, itertools, random
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    den=den+torch.where(torch.abs(den)<1e-9,torch.ones_like(den)*1e-9,torch.zeros_like(den))
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den
    return torch.stack([px,py],1)
def coll(A,B,C):
    v=B-A
    return torch.abs(v[:,0]*(A[:,1]-C[:,1])-(A[:,0]-C[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def cc4(W1,W2,W3,W4):
    a1=angPP(W1,W2,W3);a2=angPP(W1,W4,W3)
    return torch.min((a1-a2).abs(),(a1+a2-3.14159265).abs())
print('config scan',flush=True)
n=512
t0=time.time()
hits=[]
for round in range(30):
    P,okm0=gen_harm(n,100+round)
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    O=torch.zeros_like(A)  # unit circle center
    E=lineX_gpu(A,C,B,D)
    # tangent at V on unit circle: direction perpendicular to radius V; tangent line at A: x*A.x+y*A.y=1 (unit circle)
    # intersection of tangents at P1,P2 for unit circle: solve [P1;P2] x = 1
    def tangentX(V1,V2):
        M=torch.stack([V1,V2],1)  # n x 2 x 2 rows V1,V2
        rhs=torch.ones(V1.shape[0],2,1,device=dev)
        try: sol=torch.linalg.solve(M,rhs)
        except Exception: return torch.full_like(V1,float('nan'))
        return sol.squeeze(2)
    Tac=tangentX(A,C)
    Tbd=tangentX(B,D)
    # midpoints
    mAB=(A+B)/2;mBC=(B+C)/2;mCD=(C+D)/2;mDA=(D+A)/2
    mAC=(A+C)/2;mBD=(B+D)/2
    objs={'A':A,'B':B,'C':C,'D':D,'O':O,'E':E,'Tac':Tac,'Tbd':Tbd,'mAB':mAB,'mBC':mBC,'mCD':mCD,'mDA':mDA,'mAC':mAC,'mBD':mBD}
    keys=list(objs.keys())
    # finite mask (T points can be inf for parallel tangents)
    fin=torch.ones(n,dtype=torch.bool,device=dev)
    for k in ['Tac','Tbd']:
        fin &= torch.isfinite(objs[k]).all(1) & (torch.norm(objs[k],dim=1)<50)
    idxkeys=[k for k in keys]
    # collinear triples: only test mixed-type triples, skip known classical (A,E,C trivially collinear etc — detect via same-line vertex pairs hmm — just log and hand-filter)
    for t in itertools.combinations(idxkeys,3):
        # skip triples trivially collinear: any triple contained in {A,E,C} or {B,E,D}
        s=set(t)
        if s<= {'A','C','E'} or s<= {'B','D','E'}: continue
        c=coll(objs[t[0]],objs[t[1]],objs[t[2]])
        c=torch.where(fin,c,torch.ones_like(c)*9)
        fr=(c<1e-3).float().mean().item()
        if fr>0.97:
            hits.append((round,'coll',''.join(t),fr));print('HIT coll',t,'%.2f'%fr,'round',round,flush=True)
    # concyc quadruples: must include at least one non-vertex object (all-vertex trivially concyclic)
    for q in itertools.combinations(idxkeys,4):
        if set(q)<={'A','B','C','D'}: continue
        d=cc4(objs[q[0]],objs[q[1]],objs[q[2]],objs[q[3]])
        d=torch.where(fin,d,torch.ones_like(d)*9)
        fr=(d<1e-3).float().mean().item()
        if fr>0.97:
            hits.append((round,'ccyc',''.join(q),fr));print('HIT ccyc',q,'%.2f'%fr,'round',round,flush=True)
print('time',time.time()-t0,'total',len(hits),flush=True)
pickle.dump(hits,open('config_hits.pkl','wb'))
