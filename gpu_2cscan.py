# conditioned two-circle quadrilateral scanner — the single-conic-escape tier
exec(open("gpu_2circ.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def params2quad(th):
    # th: (n,6): a2, cx, cy, logr, c1, c2   (a1 fixed 0)
    a2,cx,cy,lr,c1,c2=th[:,0],th[:,1],th[:,2],th[:,3],th[:,4],th[:,5]
    rr=torch.exp(lr)
    A=torch.stack([torch.ones_like(a2),torch.zeros_like(a2)],dim=-1)
    B=torch.stack([torch.cos(a2),torch.sin(a2)],dim=-1)
    cen=torch.stack([cx,cy],dim=-1)
    C=cen+rr.unsqueeze(-1)*torch.stack([torch.cos(c1),torch.sin(c1)],dim=-1)
    D=cen+rr.unsqueeze(-1)*torch.stack([torch.cos(c2),torch.sin(c2)],dim=-1)
    return A,B,C,D,cen,rr

def conds2(cname,A,B,C,D,cen,rr):
    o=objs2_t(A,B,C,D,cen,rr)
    E,F,G=o['E'],o['F'],o['G']
    if cname=='parABCD':  # chord AB parallel chord CD
        return cr2(B-A,D-C)/(torch.norm(B-A,dim=-1)*torch.norm(D-C,dim=-1)).clamp(min=1e-12)
    if cname=='reim':  # A,U1,C collinear (chord through intersection point)
        return coldev_t(A,o['U1'],C)
    if cname=='reim2':  # both chords through U1: A,U1,C and B,U1,D — combine in scan as single? use product-sum
        return coldev_t(A,o['U1'],C).abs()+coldev_t(B,o['U1'],D).abs()
    if cname=='ortho2c':
        return dt2(C-A,D-B)
    if cname=='tangentcirc':
        dd=torch.norm(cen,dim=-1)
        return (dd-(1+rr)).abs().minimum((dd-(1-rr).abs()).abs())
    if cname=='concentric':
        return torch.norm(cen,dim=-1)
    if cname=='eqrad':
        return rr-1.0
    raise KeyError(cname)

def solve2(th0,cname,niter=90):
    th=th0.clone()
    for it in range(niter):
        A,B,C,D,cen,rr=params2quad(th)
        v=conds2(cname,A,B,C,D,cen,rr)
        if (v.abs()<1e-13).all(): break
        h=1e-6
        J=[]
        for i in range(6):
            t2=th.clone();t2[:,i]+=h
            A2,B2,C2,D2,cen2,rr2=params2quad(t2)
            v2=conds2(cname,A2,B2,C2,D2,cen2,rr2)
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-24)&(v.abs()>=1e-13)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dth=torch.clamp(J*scale.unsqueeze(1),-0.4,0.4)
        for k in range(6):
            th[:,k]=th[:,k]+torch.where(act,dth[:,k],torch.zeros_like(v))
    A,B,C,D,cen,rr=params2quad(th)
    final=conds2(cname,A,B,C,D,cen,rr).abs()
    return th,final<1e-9

def concl2(A,B,C,D,o):
    # non-vacuous incidence battery
    X1,Y1,Z1,W1=o['Adc1'],o['Bcc1'],o['Acc1'],o['Bdc1']
    X2,Y2,Z2,W2=o['Adc2'],o['Bcc2'],o['Acc2'],o['Bdc2']
    E,F,G,U1,U2=o['E'],o['F'],o['G'],o['U1'],o['U2']
    out={}
    out['cycX1Y1Y2X2']=cycdev_t(X1,Y1,Y2,X2)
    out['cycZ1W1W2Z2']=cycdev_t(Z1,W1,W2,Z2)
    out['cycX1Z1Z2X2']=cycdev_t(X1,Z1,Z2,X2)
    out['cycY1W1W2Y2']=cycdev_t(Y1,W1,W2,Y2)
    I1=lineX_t(X1,Y1,X2,Y2)
    I2=lineX_t(Z1,W1,Z2,W2)
    out['colI1U1U2']=coldev_t(I1,U1,U2)
    out['colI2U1U2']=coldev_t(I2,U1,U2)
    out['colEU1U2']=coldev_t(E,U1,U2)
    out['colGU1U2']=coldev_t(G,U1,U2)
    out['colI1I2U1']=coldev_t(I1,I2,U1)
    out['colI1I2G']=coldev_t(I1,I2,G)
    out['colI1I2E']=coldev_t(I1,I2,E)
    par1=cr2(Y1-X1,Y2-X2).abs()/(torch.norm(Y1-X1,dim=-1)*torch.norm(Y2-X2,dim=-1)).clamp(min=1e-12)
    out['parX1Y1X2Y2']=par1
    par2=cr2(W1-Z1,W2-Z2).abs()/(torch.norm(W1-Z1,dim=-1)*torch.norm(W2-Z2,dim=-1)).clamp(min=1e-12)
    out['parZ1W1Z2W2']=par2
    # miquel-ish: circle through U1,U2 and points
    out['cycEU1U2G']=cycdev_t(E,U1,U2,G)
    out['cycI1I2U1U2']=cycdev_t(I1,I2,U1,U2)
    # expanded battery v2
    K1=lineX_t(X1,Y1,Z1,W1);K2=lineX_t(X2,Y2,Z2,W2)
    # E2/F2 objects: second iscts of lines CD/AB with circle Omega=(U1,U2,E)
    cO=circum_t(U1,U2,E)
    rO=torch.norm(U1-cO,dim=-1).clamp(min=1e-9)
    def lcs(p1,p2,through):
        dirv=p2-p1
        dd=(dirv*dirv).sum(-1).clamp(min=1e-24)
        w=through-cO
        return through+(-2*(w*dirv).sum(-1)/dd).unsqueeze(-1)*dirv
    E2=lcs(C,D,E);F2=lcs(A,B,E)
    # lines AD,BC,AC,BD meet Omega again at?
    G_ad=lcs(A,D,lineX_t(A,D,A,D)*0+A)  # need through-point on Omega — none known; skip
    out['colE2F2U1']=coldev_t(E2,F2,U1)
    out['colE2F2U2']=coldev_t(E2,F2,U2)
    out['colE2F2E']=coldev_t(E2,F2,E)
    out['colE2F2G']=coldev_t(E2,F2,G)
    out['colE2F2O']=coldev_t(E2,F2,torch.zeros_like(A))
    # E2/F2 vs original circle intersections: circle E2F2U1U2 trivially Omega. test E2F2 line vs radical axis parallel
    dr=U2-U1;dE=F2-E2
    out['parE2F2U1U2']=(cr2(dE,dr).abs()/(torch.norm(dE,dim=-1)*torch.norm(dr,dim=-1)).clamp(min=1e-12))
    # does line E2F2 pass through center of Omega — i.e. E2F2 diameter?
    out['diamE2F2']=coldev_t(E2,F2,cO)
    # circle through E2,F2 tangent? or E2F2 = EF-related: collinear with F point of quad
    out['colE2F2F']=coldev_t(E2,F2,F)
    out['colE2F2I1']=coldev_t(E2,F2,I1)
    # hexagon-chord concurrences: do chords U1U2/X1Y1/etc of omega1 concur pairwise on Omega?
    out['colU1U2E2']=coldev_t(U1,U2,E2)  # E2 on radical axis?
    out['colU1U2F2']=coldev_t(U1,U2,F2)
    # circle through E2,F2 + grid points
    def onc4(p,q,r,s):
        c=circum_t(p,q,r);rr=torch.norm(p-c,dim=-1).clamp(min=1e-9)
        return ((torch.norm(s-c,dim=-1)-rr).abs()/rr)
    out['cycE2F2EI1']=onc4(E2,F2,E,I1)
    out['cycE2F2EG']=onc4(E2,F2,E,G)
    out['cycE2F2EF']=onc4(E2,F2,E,F)
    out['cycE2F2X1Y2']=onc4(E2,F2,X1,Y2)
    # line E2F2 vs omega intersections concurrence
    out['colE2I2U1']=coldev_t(E2,I2,U1)
    out['colF2I1U1']=coldev_t(F2,I1,U1)
    out['colE2I1x']=coldev_t(E2,I1,torch.zeros_like(A))  # placeholder noise
    # I1E2 / I1F2 trivially collinear (defining) — skip
    # I2 position vs connectors
    out['colI2E2x']=coldev_t(I2,E2,X1)
    out['oncI2b']=onc4(U1,U2,E,I2)
    cI=circum_t(U1,U2,E)
    rI=torch.norm(U1-cI,dim=-1).clamp(min=1e-9)
    for nm,P in [('I1',I1),('I2',I2),('K1',K1),('K2',K2),('F',F),('G',G)]:
        out['onc'+nm]=(torch.norm(P-cI,dim=-1)-rI).abs()/rI
    out['colK1K2E']=coldev_t(K1,K2,E)
    out['colK1K2G']=coldev_t(K1,K2,G)
    out['colI1I2K1']=coldev_t(I1,I2,K1)
    out['colI1EF']=coldev_t(I1,E,F)
    out['colK1K2U1']=coldev_t(K1,K2,U1)
    out['cycX1Y1K2U1']=cycdev_t(X1,Y1,K2,U1)
    out['cycX1Y1Z1W2']=cycdev_t(X1,Y1,Z1,W2)
    out['cycX1Z1Y2W2']=cycdev_t(X1,Z1,Y2,W2)
    # intersections of cross-connectors
    J1=lineX_t(X1,Z1,X2,Z2)
    J2=lineX_t(Y1,W1,Y2,W2)
    out['oncJ1']=(torch.norm(J1-cI,dim=-1)-rI).abs()/rI
    out['oncJ2']=(torch.norm(J2-cI,dim=-1)-rI).abs()/rI
    out['colJ1J2E']=coldev_t(J1,J2,E)
    return out

def scan2c(cname,bSZ=256,nbatch=3,seed0=0):
    hits={};tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0*13+nb)
        th=torch.rand(bSZ,6,generator=g)
        th[:,0]=th[:,0]*3.5+0.4
        th[:,1:3]=th[:,1:3]*1.4-0.7
        th[:,3]=th[:,3]*1.0-0.7
        th[:,4]=th[:,4]*2*np.pi
        th[:,5]=th[:,4]+th[:,5]*3.0+0.4
        th=th.to(dev)
        th2,conv=solve2(th,cname)
        A,B,C,D,cen,rr=params2quad(th2)
        good=conv
        A,B,C,D,cen,rr=A[good],B[good],C[good],D[good],cen[good],rr[good]
        if len(A)<10: continue
        o=objs2_t(A,B,C,D,cen,rr)
        # validity: finite E,F moderate
        magn=torch.stack([torch.norm(o['F'],dim=-1),torch.norm(o['G'],dim=-1)],dim=1).max(1).values
        fin=torch.isfinite(magn)&(magn<80)
        for key in ['A','B']: pass
        idx=torch.arange(len(A),device=dev)[fin]
        if len(idx)<10: continue
        A,B,C,D,cen,rr=A[fin],B[fin],C[fin],D[fin],cen[fin],rr[fin]
        o=objs2_t(A,B,C,D,cen,rr)
        cc=concl2(A,B,C,D,o)
        tot+=len(A)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.6}
    print('2C',cname,'n',tot,'HITS',real if real else '{}',flush=True)
    return real

if __name__=='__main__':
    print('dev',dev,'two-circle conditioned scan',flush=True)
    conds=sys.argv[1:] or ['parABCD','reim','ortho2c','tangentcirc','eqrad']
    for c in conds:
        scan2c(c)
    print('2cscan done',flush=True)
