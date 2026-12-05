# metric-equality volume scan: angle-system X in harmonic quads; test distance equalities/ratios:
# XA=XC? XB=XD? XA=XB? XA*XC=XB*XD? XA/XB=XC/XD? etc — the metric closure tests
import torch, time, itertools, random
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
def lineX_gpu(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1];x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/(den+1e-12)
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/(den+1e-12)
    return torch.stack([px,py],1)
def vertcount(sys):
    vs=set()
    for c in sys:
        vs.add(c[0][0]);vs.add(c[0][1]);vs.add(c[1][0]);vs.add(c[1][1])
    return len(vs)
OUT=open('adjmet2_hits.log','w',buffering=1)
print('adjmet scan',flush=True)
random.seed(97)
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
t0=time.time();scanned=0;hits=0
def gen_adj(n,seed):
    # cyclic quads with AB*BC=CD*DA (adjacent-product, NON-classical): sin(a/2)sin(b/2)=sin(c/2)sin(d/2)
    g=torch.Generator(device=dev).manual_seed(seed+999)
    a=torch.rand(n,device=dev,generator=g)*2.0+0.5
    b=torch.rand(n,device=dev,generator=g)*2.0+0.5
    c=torch.rand(n,device=dev,generator=g)*2.0+0.5
    for it in range(60):
        d=2*torch.pi-a-b-c
        f=torch.sin(a/2)*torch.sin(b/2)-torch.sin(c/2)*torch.sin(d/2)
        df=-torch.sin(c/2)*torch.cos(d/2)*0.5*(-1)*0+torch.cos(c/2)*torch.sin(d/2)*0.5+torch.sin(c/2)*torch.cos(d/2)*0.5
        # df/dc: d/dc[-sin(c/2)sin(d/2)] with dd/dc=-1: -(0.5cos(c/2)sin(d/2) - 0.5 sin(c/2)cos(d/2))
        df=-(0.5*torch.cos(c/2)*torch.sin(d/2)-0.5*torch.sin(c/2)*torch.cos(d/2))
        step=f/(df+1e-9)
        step=torch.clamp(step,-0.2,0.2)
        c=c-step
    d=2*torch.pi-a-b-c
    ok=(d>0.4)&(c>0.4)&(d<4.6)&(c<4.6)
    th=torch.zeros(n,device=dev)
    pts=[]
    for arc in [a,b,c,d]:
        pts.append(torch.stack([torch.cos(th),torch.sin(th)],1))
        th=th+arc
    return torch.stack(pts,1),ok
P,okm0=gen_adj(n,5)
E=lineX_gpu(P[:,0],P[:,2],P[:,1],P[:,3])
seen=set()
for trial in range(3000):
    c1=random.choice(CONS);c2=random.choice(CONS)
    if c1==c2:continue
    sys=(c1,c2)
    if sys in seen: continue
    seen.add(sys)
    scanned+=1
    if vertcount(sys)<4: continue
    # skip definitional isosceles: any constraint ((v,o1),(w,o2)) with {v,o1}=={w,o2} as angle endpoints in one triangle
    def is_iso(c):
        return {c[0][0],c[0][1]}=={c[1][0],c[1][1]}
    if is_iso(c1) or is_iso(c2): continue
    rE=resid_da(P,E,sys[0],sys[1])
    if (torch.max(torch.abs(rE),dim=1).values<1e-6).float().mean().item()>0.9:
        continue
    X,cc=solveda(P,sys)
    far=torch.norm(X-E,dim=1)>0.05
    okm=(cc&far)&inside_mask(P,X)
    if okm.sum()<200:continue  # need near-universal validity for metric exactness to be meaningful
    Xv=X[okm];Pv=P[okm]
    d=[torch.norm(Xv-Pv[:,k],dim=1) for k in range(4)]
    tests={
      'XAeqXC': (d[0]-d[2]).abs(),
      'XBeqXD': (d[1]-d[3]).abs(),
      'XAeqXB': (d[0]-d[1]).abs(),
      'XCeqXD': (d[2]-d[3]).abs(),
      'XAeqXD': (d[0]-d[3]).abs(),
      'XBeqXC': (d[1]-d[2]).abs(),
      'prod1324': (d[0]*d[2]-d[1]*d[3]).abs(),
      'prod12234': (d[0]*d[1]-d[2]*d[3]).abs(),
      'prod1423': (d[0]*d[3]-d[1]*d[2]).abs(),
    }
    for nm,val in tests.items():
        fr=(val<1e-3).float().mean().item()
        if fr>0.98:
            hits+=1
            OUT.write('HIT %s %.3f %s\n'%(nm,fr,sys))
            print('HIT',nm,'%.2f'%fr,sys,flush=True)
print('DONE scanned',scanned,'hits',hits,'time','%.0f'%(time.time()-t0),flush=True)
