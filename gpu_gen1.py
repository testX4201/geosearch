# general (non-cyclic) quadrilateral conditioned scanner
import torch, numpy as np, sys
dev='cuda' if torch.cuda.is_available() else 'cpu'
torch.set_default_dtype(torch.float64)

def cr(a,b): return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def dt(a,b): return (a*b).sum(-1)

def mkquad_gen_t(params):
    # params (B,4): cx,cy,dx,dy; A=(0,0),B=(1,0)
    B=params.shape[0]
    A=torch.zeros(B,2,device=params.device)
    Bp=torch.zeros(B,2,device=params.device)
    Bp=Bp.clone();Bp[:,0]=1.0
    C=torch.stack([params[:,0],params[:,1]],dim=1)
    D=torch.stack([params[:,2],params[:,3]],dim=1)
    return torch.stack([A,Bp,C,D],dim=1)  # (B,4,2)

def convex_ok_t(pts):
    crs=[]
    for i in range(4):
        a=pts[:,i];b=pts[:,(i+1)%4];c=pts[:,(i+2)%4]
        crs.append(cr(b-a,c-b))
    m=torch.stack(crs,dim=1).min(dim=1).values
    return m>1e-4

def lineX_t(P1,P2,P3,P4):
    d1=P2-P1; d2=P4-P3
    den=cr(d1,d2)
    t=cr(P3-P1,d2)/torch.where(den.abs()<1e-13,torch.tensor(float('nan'),device=P1.device),den)
    return P1+d1*t.unsqueeze(-1)

def coldev_t(A,Bp,C):
    return torch.abs(cr(Bp-A,C-A))/(torch.norm(Bp-A,dim=-1)+1e-300)

def circum_t(P1,P2,P3):
    M=torch.stack([torch.stack([2*(P2[...,0]-P1[...,0]),2*(P2[...,1]-P1[...,1])],dim=-1),
                   torch.stack([2*(P3[...,0]-P1[...,0]),2*(P3[...,1]-P1[...,1])],dim=-1)],dim=-2)
    rhs=torch.stack([(P2*P2).sum(-1)-(P1*P1).sum(-1),(P3*P3).sum(-1)-(P1*P1).sum(-1)],dim=-1)
    eps=1e-11*torch.eye(2,device=M.device).expand(M.shape[:-2]+(2,2))
    sol=torch.linalg.solve(M+eps,rhs.unsqueeze(-1)).squeeze(-1)
    bad=torch.isnan(sol).any(-1)|torch.isinf(sol).any(-1)|(torch.norm(sol,dim=-1)>1e8)
    sol=torch.where(bad.unsqueeze(-1),torch.full_like(sol,1e7),sol)
    return sol

def gobjs_t(pts):
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    d={'A':A,'B':B,'C':C,'D':D}
    d['E']=lineX_t(A,B,C,D)
    d['F']=lineX_t(A,D,B,C)
    d['G']=lineX_t(A,C,B,D)
    d['N1']=(A+C)/2
    d['N2']=(B+D)/2
    d['MA']=(B+C)/2;d['MB']=(C+D)/2;d['MC']=(D+A)/2;d['MD']=(A+B)/2
    d['midEF']=(d['E']+d['F'])/2
    # maltitude point: intersection of perpendiculars from midpoints of sides (perp bisectors concur iff cyclic; maltitudes concur always!)
    # maltitudes: line through midpoint of side perpendicular to OPPOSITE side — they concur at anticenter-ish H'
    # compute intersection of two maltitudes
    def malt(mid,s1,s2):
        dd=s2-s1
        n=torch.stack([-dd[...,1],dd[...,0]],dim=-1)
        return mid,n
    midAB=(A+B)/2;midCD=(C+D)/2;midBC=(B+C)/2;midDA=(D+A)/2
    m1,n1=malt(midAB,C,D)  # through midAB perp CD
    m2,n2=malt(midCD,A,B)
    d['ANTI']=lineX_t(m1,m1+n1,m2,m2+n2)  # anticenter
    # perpendicular bisector intersection of diagonals — circumcenter of diagonal triangle-ish
    # feet of perpendiculars from G to sides
    def foot(X,l1,l2):
        dd=l2-l1
        dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
        t=((X-l1)*dd).sum(-1,keepdim=True)
        return l1+dd*t
    for nm,l1,l2 in [('ftG_AB',A,B),('ftG_BC',B,C),('ftG_CD',C,D),('ftG_DA',D,A)]:
        d[nm]=foot(d['G'],l1,l2)
    return d

def gconds_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['ortho']=dt(C-A,D-B)
    out['tang']=la+lc-lb-ld
    out['eqdiag']=torch.norm(C-A,dim=-1)-torch.norm(D-B,dim=-1)
    out['sumsq']=la*la+lc*lc-lb*lb-ld*ld
    # angle conditions: angle A + angle C = 180 would force cyclic — AVOID (that's the cyclic slice)
    out['angAC90']=torch.atan2(cr(B-A,D-A),dt(B-A,D-A))+torch.atan2(cr(B-C,D-C),dt(B-C,D-C))-np.pi/2
    # bisector at A passes through G? hmm — bisector direction at A
    out['parEFAB']=cr(d['F']-d['E'],B-A)
    out['parEFCD']=cr(d['F']-d['E'],D-C)
    out['newton_perp']=dt(d['N2']-d['N1'],C-A)  # newton line perp diagonal?
    return out

def gconcls_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G=d['E'],d['F'],d['G']
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    # positive control: 4 side midpoints concyclic (orthodiagonal 8pt circle — center is anticenter?)
    out['ctrl_midcyc']=cyc4(d['MA'],d['MB'],d['MC'],d['MD'])
    # midpoints collinear with anticenter variants
    out['colAntiN1N2']=coldev_t(d['ANTI'],d['N1'],d['N2'])
    # Gauss line relations: N1,N2,midEF collinear ALWAYS (control)
    out['ctrl_newton']=coldev_t(d['N1'],d['N2'],d['midEF'])
    # anticenter on newton line?
    out['colAntiN1midEF']=coldev_t(d['ANTI'],d['N1'],d['midEF'])
    # feet concyc
    out['cycftG']=cyc4(d['ftG_AB'],d['ftG_BC'],d['ftG_CD'],d['ftG_DA'])
    # feet collinearities with G
    out['colftGABCD']=coldev_t(d['ftG_AB'],d['ftG_CD'],G)
    # anticenter coincides G?
    out['ANTIeqG']=torch.norm(d['ANTI']-G,dim=-1)
    # E,F,G orthocenter-type relations in general quads
    out['perpEF_N1N2']=dt(F-E,d['N2']-d['N1'])/(torch.norm(F-E,dim=-1)*torch.norm(d['N2']-d['N1'],dim=-1)+1e-300)
    # midcircle center = anticenter?
    cc=circum_t(d['MA'],d['MB'],d['MC'])
    out['midcentEqAnti']=torch.norm(cc-d['ANTI'],dim=-1)
    return out

def solveg_batch(params,cname,niter=80):
    params=params.clone()
    for it in range(niter):
        pts=mkquad_gen_t(params)
        d=gobjs_t(pts)
        v=gconds_t(pts,d)[cname]
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in range(4):
            p2=params.clone();p2[:,i]+=h
            pp2=mkquad_gen_t(p2);d2=gobjs_t(pp2)
            v2=gconds_t(pp2,d2)[cname]
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-22)&(v.abs()>=1e-12)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dts=torch.clamp(J*scale.unsqueeze(1),-0.3,0.3)
        params=params+torch.where(act.unsqueeze(1),dts,torch.zeros_like(dts))
    pts=mkquad_gen_t(params)
    d=gobjs_t(pts)
    final=gconds_t(pts,d)[cname].abs()
    return params,final<1e-10

def scangen(cname,B=384,nbatch=4):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*7+101)
        cx=1.2+torch.rand(B,generator=g)*1.0
        cy=0.4+torch.rand(B,generator=g)*0.9
        dx=-0.3+torch.rand(B,generator=g)*0.8
        dy=0.5+torch.rand(B,generator=g)*0.9
        params=torch.stack([cx,cy,dx,dy],dim=1).to(dev)
        pts=mkquad_gen_t(params)
        ok=convex_ok_t(pts)
        params=params[ok]
        if len(params)<8: continue
        params,conv=solveg_batch(params,cname)
        pts=mkquad_gen_t(params)
        ok=convex_ok_t(pts)&conv
        params=params[ok]
        if len(params)<3: continue
        pts=mkquad_gen_t(params)
        d=gobjs_t(pts)
        cc=gconcls_t(pts,d)
        tot+=len(params)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    # uncond baseline
    g=torch.Generator(device='cpu').manual_seed(1)
    cx=1.2+torch.rand(1024,generator=g);cy=0.4+torch.rand(1024,generator=g)*0.9
    dx=-0.3+torch.rand(1024,generator=g)*0.8;dy=0.5+torch.rand(1024,generator=g)*0.9
    params=torch.stack([cx,cy,dx,dy],dim=1).to(dev)
    pts=mkquad_gen_t(params)
    ok=convex_ok_t(pts)
    pts=pts[ok]
    d=gobjs_t(pts)
    cc=gconcls_t(pts,d)
    print('UNCOND fracs (n=%d):'%len(pts),flush=True)
    uc={}
    for cn,v in sorted(cc.items()):
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        uc[cn]=(vv<1e-8).float().mean().item()
        print('  ',cn,'%.3f'%uc[cn],'med %.1e'%vv.median().item(),flush=True)
    for cname in sys.argv[1:] or ['ortho','tang','eqdiag','sumsq','angAC90','parEFAB','newton_perp']:
        hits,tot=scangen(cname)
        real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,0)<0.1 and not k.startswith('ctrl')}
        ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
        print('cond',cname,'n',tot,'HITS',real,'ctrls',ctrls,flush=True)
