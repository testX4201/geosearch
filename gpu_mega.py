# MEGA overnight scan: volume + auto-triviality filters. Logs hits incrementally to /tmp/mega_hits.log
import torch, pickle, time, itertools, random, sys as sysmod, os
dev='cuda'
torch.set_grad_enabled(False)
exec(open('gpu_h2scan.py').read().split('# sanity')[0])
def resid_da(P,X,eq1,eq2):
    r1=angVX(P,X,eq1[0][0],eq1[0][1])-angVX(P,X,eq1[1][0],eq1[1][1])
    r2=angVX(P,X,eq2[0][0],eq2[0][1])-angVX(P,X,eq2[1][0],eq2[1][1])
    return torch.stack([r1,r2],1)
def solveda_x0(P,sys,X0,iters=70):
    X=X0.clone()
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
def solveda(P,sys):
    return solveda_x0(P,sys,P.mean(1).clone())
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/(den+1e-12)
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/(den+1e-12)
    return torch.stack([px,py],1)
def coll(A,B,C):
    v=B-A
    return torch.abs(v[:,0]*(A[:,1]-C[:,1])-(A[:,0]-C[:,0])*v[:,1])/(torch.norm(v,dim=1)+1e-12)
def angPP(U,V,W):
    d1=U-V;d2=W-V
    cosv=(d1*d2).sum(1)/(torch.norm(d1,dim=1)*torch.norm(d2,dim=1)+1e-12)
    return torch.acos(torch.clamp(cosv,-1,1))
def foot(X,A,B):
    v=B-A
    t=((X-A)*v).sum(1)/((v*v).sum(1)+1e-12)
    return A+t.unsqueeze(1)*v
def secondX(X,V):
    u=V-X
    t2=((X*X).sum(1)-1)/((u*u).sum(1)+1e-12)
    return X+t2.unsqueeze(1)*u
def cc4(W1,W2,W3,W4):
    a1=angPP(W1,W2,W3);a2=angPP(W1,W4,W3)
    return torch.min((a1-a2).abs(),(a1+a2-3.14159265).abs())
def vertcount(sys):
    vs=set()
    for c in sys:
        vs.add(c[0][0]);vs.add(c[0][1]);vs.add(c[1][0]);vs.add(c[1][1])
    return len(vs)
OUT=open('/tmp/mega_hits.log','w',buffering=1)
print('mega scan start',flush=True)
random.seed(int(time.time())%100000)
CONS=[]
for v in range(4):
    for w in range(4):
        if v==w:continue
        for o1 in range(4):
            if o1==v:continue
            for o2 in range(4):
                if o2==w:continue
                CONS.append(((v,o1),(w,o2)))
n=256
t0=time.time()
scanned=0;hits=0
gen_seed=5
for round in range(400):
    P,okm0=gen_harm(n,gen_seed+round)
    E=lineX_gpu(P[:,0],P[:,2],P[:,1],P[:,3])
    for rep in range(40):
        c1=random.choice(CONS);c2=random.choice(CONS)
        if c1==c2:continue
        sys=(c1,c2)
        scanned+=1
        # FILTER: 4-vertex spanning only (PLAYBOOK v3)
        if vertcount(sys)<4: continue
        rE=resid_da(P,E,sys[0],sys[1])
        if (torch.max(torch.abs(rE),dim=1).values<1e-6).float().mean().item()>0.9:
            continue
        X,cc=solveda(P,sys)
        far=torch.norm(X-E,dim=1)>0.05
        okm=(cc&far)&inside_mask(P,X)
        if okm.sum()<n//5:continue
        Xv=X[okm];Pv=P[okm];Ev=E[okm]
        F=[foot(X,P[:,k],P[:,(k+1)%4]) for k in range(4)]
        Q=[secondX(X,P[:,k]) for k in range(4)]
        Fv=[f[okm] for f in F];Qv=[q[okm] for q in Q]
        def rep_hit(tag,fr):
            global hits
            hits+=1
            OUT.write('HIT %s %.3f %s round%d\n'%(tag,fr,sys,round))
        # Q collinearity triples (cross-circle content)
        for i,j,k in itertools.combinations(range(4),3):
            c=coll(Qv[i],Qv[j],Qv[k])
            fr=(c<2e-3).float().mean().item()
            if fr>0.97: rep_hit('Qcoll%d%d%d'%(i,j,k),fr);print('HIT Qcoll%d%d%d'%(i,j,k),'%.2f'%fr,sys,'round',round,flush=True)
        # F-Q cross collinearities
        for i in range(4):
            for j in range(4):
                if i==j:continue
                c=coll(Fv[i],Qv[j],Ev)
                fr=(c<2e-3).float().mean().item()
                if fr>0.97: rep_hit('F%dQ%dE'%(i,j),fr);print('HIT F%dQ%dE'%(i,j),'%.2f'%fr,sys,'round',round,flush=True)
        # Q points with vertex pairs collinear
        for i in range(4):
            for a,b in itertools.combinations(range(4),2):
                c=coll(Qv[i],Pv[:,a],Pv[:,b])
                fr=(c<2e-3).float().mean().item()
                if fr>0.97: rep_hit('Q%d_v%d%d'%(i,a,b),fr);print('HIT Q%d_v%d%d'%(i,a,b),'%.2f'%fr,sys,'round',round,flush=True)
        # F-Q concyc mixed
        for qi in range(4):
            sel=[0,1,2]
            d=cc4(Fv[(qi+1)%4],Fv[(qi+2)%4],Fv[(qi+3)%4],Qv[qi])
            fr=(d<2e-3).float().mean().item()
            if fr>0.97: rep_hit('FQmix%d'%qi,fr);print('HIT FQmix%d'%qi,'%.2f'%fr,sys,'round',round,flush=True)
    if round%20==0:
        print('round',round,'scanned',scanned,'hits',hits,'time','%.0f'%(time.time()-t0),flush=True)
print('DONE scanned',scanned,'hits',hits,'time',time.time()-t0,flush=True)
