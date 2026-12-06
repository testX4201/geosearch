import torch,numpy as np,time
exec(open('cubic_machine.py').read().split('def test')[0])
dev='cuda'
def cubic_conic_intersect_np(coeff,circ_c,circ_r):
    """coeff: (10,) numpy cubic; circle center/radius. substitute parametric angle: x=cx+r cos, y=cy+r sin,
    get trig polynomial; sample densely + refine — crude but robust enough for probing."""
    # use power-reduction: evaluate on fine grid of theta, find sign changes, bisect
    ths=np.linspace(0,2*np.pi,20001)
    x=circ_c[0]+circ_r*np.cos(ths);y=circ_c[1]+circ_r*np.sin(ths)
    c=coeff
    v=(c[0]*x**3+c[1]*x*x*y+c[2]*x*y*y+c[3]*y**3+c[4]*x*x+c[5]*x*y+c[6]*y*y+c[7]*x+c[8]*y+c[9])
    sgn=np.sign(v)
    idx=np.nonzero(sgn[:-1]*sgn[1:]<0)[0]
    roots=[]
    for i in idx:
        lo,hi=ths[i],ths[i+1]
        for _ in range(60):
            mid=(lo+hi)/2
            xm=circ_c[0]+circ_r*np.cos(mid);ym=circ_c[1]+circ_r*np.sin(mid)
            vm=(c[0]*xm**3+c[1]*xm*xm*ym+c[2]*xm*ym*ym+c[3]*ym**3+c[4]*xm*xm+c[5]*xm*ym+c[6]*ym*ym+c[7]*xm+c[8]*ym+c[9])
            if np.sign(vm)==sgn[i]: lo=mid
            else: hi=mid
        roots.append((lo+hi)/2)
    return [(circ_c[0]+circ_r*np.cos(t),circ_c[1]+circ_r*np.sin(t)) for t in roots]
def probe_deep(nconfig=40):
    gen=torch.Generator(device=dev);gen.manual_seed(0)
    n=nconfig
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
    H,O,Gc=tri_objects(E,F,G)
    pts9=torch.stack([E,F,G,H,A,B,C,D,O],1)
    coeff=cubic_coeffs(pts9)
    # objects for incidence testing
    hs={nm:tri_objects(*tt)[0] for nm,tt in [('hABC',(A,B,C)),('hABD',(A,B,D)),('hACD',(A,C,D)),('hBCD',(B,C,D))]}
    results=[]
    for i in range(nconfig):
        cf=coeff[i].cpu().numpy()
        # circumcircle is unit circle (points on unit circle)
        roots=cubic_conic_intersect_np(cf,np.array([0.,0.]),1.0)
        # the 4 known vertices angles
        va=[th[i,j].item()%(2*np.pi) for j in range(4)]
        deep=[]
        for r in roots:
            ang=np.arctan2(r[1],r[0])%(2*np.pi)
            if min(min(abs(ang-v),abs(ang-v+2*np.pi),abs(ang-v-2*np.pi)) for v in va)>1e-4:
                deep.append(r)
        if len(deep)!=2:
            results.append(('badrootcount',len(deep)))
            continue
        P=np.array(deep[0]);Q=np.array(deep[1])
        # incidence tests: is midpoint of PQ on classical lines? does line PQ pass through E/F/G/H/O?
        mid=(P+Q)/2
        def linedev(X,Y,Z):
            d=Y-X;return abs(np.cross(d,Z-X))/max(np.linalg.norm(d),1e-12)/max(np.linalg.norm(Z-X),1e-9)
        tests={}
        for nm,pt in [('E',E[i].cpu().numpy()),('F',F[i].cpu().numpy()),('G',G[i].cpu().numpy()),('H',H[i].cpu().numpy()),('O',O[i].cpu().numpy()),('hABC',hs['hABC'][i].cpu().numpy())]:
            tests['PQthru'+nm]=linedev(P,Q,pt)
        # chord midpoint vs center line hmm
        results.append(tests)
    # aggregate
    keys=[k for r in results if isinstance(r,dict) for k in r]
    for k in sorted(set(keys)):
        vals=np.array([r[k] for r in results if isinstance(r,dict) and k in r])
        print(k,'med',np.median(vals),'min',vals.min(),'frac<1e-8',(vals<1e-8).mean())
    bad=[r for r in results if not isinstance(r,dict)]
    print('badrootcount cases:',len(bad),'of',nconfig)
    print('DEEPDONE',flush=True)
probe_deep()
