# v4: full discovery scan at the exact IMO-type conditional point X in harmonic quads
# measure ALL relations at X: angle sums/diffs, distance ratios, incidences — diff vs control
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def angat(P1,V,P2):
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    return torch.acos(((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1))

def solve_X(P,damping=True):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    X=(A+B+C+D)/4
    def resid(X):
        return torch.stack([angat(X,A,B)-angat(X,C,D),angat(X,B,C)-angat(X,D,A)],-1)
    for it in range(200):
        r=resid(X)
        h=1e-6
        Xh1=X.clone();Xh1[:,0]+=h
        Xh2=X.clone();Xh2[:,1]+=h
        r1=resid(Xh1);r2=resid(Xh2)
        J=torch.stack([(r1-r)/h,(r2-r)/h],-1)
        JJ=J.permute(0,2,1)@J+1e-5*torch.eye(2,device=dev)
        rhs=J.permute(0,2,1)@(-r.unsqueeze(-1))
        step=torch.linalg.solve(JJ,rhs).squeeze(-1)
        # damp large steps
        norm=torch.sqrt((step*step).sum(-1,keepdim=True)).clamp_max(0.3)
        step=step/torch.sqrt((step*step).sum(-1,keepdim=True)).clamp_min(1e-12)*norm
        X=X+step
        if torch.abs(r).max()<1e-11:break
    conv=torch.abs(resid(X)).max(-1).values<1e-6
    return X,conv

def scan_relations(X,P,conv,tag):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    V={'A':A,'B':B,'C':C,'D':D,'X':X}
    out={}
    # 1. all angle-pair sums at X over vertex pairs
    vp=list(itertools.combinations('ABCD',2))
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        s=angat(V[a],X,V[b])+angat(V[c],X,V[d])
        for target,nm in [(np.pi,'pi'),(np.pi/2,'pi/2')]:
            frac=(torch.abs(s-target)<2e-3).float().mean().item()
            out[('sum',nm,a+b,c+d)]=frac
    # 2. angle differences = 0 (angle equalities at X)
    for (a,b),(c,d) in itertools.combinations(vp,2):
        dd=torch.abs(angat(V[a],X,V[b])-angat(V[c],X,V[d]))
        out[('angeq',a+b,c+d)]=(dd<2e-3).float().mean().item()
    # 3. distance ratio relations: |XV1|/|XV2| vs vertex-side ratios hmm — measure |XA|*|XC| vs |XB|*|XD|
    def dist(U,W):return torch.sqrt(((U-W)**2).sum(-1)+1e-18)
    dXA,dXB,dXC,dXD=[dist(X,V[v]) for v in 'ABCD']
    out[('prod','XA*XC','XB*XD')]=((torch.abs(dXA*dXC-dXB*dXD)/(dXA*dXC+dXB*dXD+1e-9))<1e-3).float().mean().item()
    for x,y in [('XA','XB'),('XA','XC'),('XA','XD'),('XB','XC'),('XB','XD'),('XC','XD')]:
        r={'XA':dXA,'XB':dXB,'XC':dXC,'XD':dXD}[x]/{'XA':dXA,'XB':dXB,'XC':dXC,'XD':dXD}[y]
        # ratio constant across configs? measure coefficient of variation
        cv=(r.std()/r.mean().clamp_min(1e-9)).item()
        out[('ratiocv',x,y)]=cv
    # 4. incidence: X collinear with notable pairs
    obj=build_h4_objects(P,None)
    keyobj=['O','X' if False else 'midAC','midBD','tgAC','tgBD']
    for k in keyobj:
        if k not in obj:continue
        for k2 in keyobj:
            if k2<=k or k2 not in obj:continue
            q1,q2=obj[k],obj[k2]
            cr=(q2[:,0]-q1[:,0])*(X[:,1]-q1[:,1])-(q2[:,1]-q1[:,1])*(X[:,0]-q1[:,0])
            scale=(torch.abs(q2[:,0]-q1[:,0])+torch.abs(X[:,1]-q1[:,1])+1e-9)
            out[('coll',k,k2)]=(torch.abs(cr)/scale<1e-4).float().mean().item()
    # 5. power-type: XA*XB etc vs squared distances of segments
    return out

if __name__=='__main__':
    t0=time.time()
    torch.manual_seed(0)
    Ph=gen_harmonic_torch(1024,0)
    Xh,convh=solve_X(Ph)
    print('harm conv frac %.2f'%convh.float().mean().item())
    rh=scan_relations(Xh,Ph,convh,'harmonic')
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(1024,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    Pg=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    Xg,convg=solve_X(Pg)
    rg=scan_relations(Xg,Pg,convg,'gen')
    print('=== RELATION SCAN (harm frac / gen frac) ===')
    for k in rh:
        hv,gv=rh[k],rg.get(k,0)
        flag=' <<<<' if hv>0.7 and gv<0.15 else ''
        print('%-40s harm %.2f gen %.2f%s'%(str(k),hv,gv,flag))
    pickle.dump({'rh':rh,'rg':rg},open('/tmp/condscan4.pkl','wb'))
    print('time',time.time()-t0)
