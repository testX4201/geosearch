# pure tangential (non-cyclic) quads: incenter-object scan — never scanned family
exec(open("gpu_gen1.py").read().split("if __name__")[0])
import torch,numpy as np

def tang_objs(pts):
    d=gobjs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    def bisect_line(V,P1,P2):
        u1=(P1-V)/(torch.norm(P1-V,dim=-1,keepdim=True)+1e-300)
        u2=(P2-V)/(torch.norm(P2-V,dim=-1,keepdim=True)+1e-300)
        return V,V+u1+u2
    l1a,l1b=bisect_line(A,B,D)
    l2a,l2b=bisect_line(B,C,A)
    I=lineX_t(l1a,l1b,l2a,l2b)
    d['I']=I
    def foot(X,l1,l2):
        dd=l2-l1
        dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
        t=((X-l1)*dd).sum(-1,keepdim=True)
        return l1+dd*t
    for nm,l1,l2 in [('T1',A,B),('T2',B,C),('T3',C,D),('T4',D,A)]:
        d[nm]=foot(I,l1,l2)
    return d

def tang_concls(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G=d['E'],d['F'],d['G']
    I=d['I']
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    # classical controls: touchpoint connectors through G? (Newton-classical for tangential)
    out['colT1T3G']=coldev_t(d['T1'],d['T3'],G)
    out['colT2T4G']=coldev_t(d['T2'],d['T4'],G)
    out['ctrl_newtonI']=coldev_t(I,d['N1'],d['N2'])
    # deeper: touchpoint connectors intersections vs diagonal objects
    X=lineX_t(d['T1'],d['T3'],d['T2'],d['T4'])
    out['XeqG']=torch.norm(X-G,dim=-1)
    out['XeqI']=torch.norm(X-I,dim=-1)
    # incenter relations with anticenter/E/F
    out['colIEF']=coldev_t(I,E,F)
    out['colIAnti']=coldev_t(I,d['ANTI'],G)
    # touchpoint-intersection concurrency with diagonals: do T1T3,T2T4,AC concur?
    Y=lineX_t(d['T1'],d['T3'],A,C)
    Z=lineX_t(d['T2'],d['T4'],A,C)
    out['YZeq']=torch.norm(Y-Z,dim=-1)
    # incenter-diagonal angle bisections
    out['cycT1T2T3G']=cyc4(d['T1'],d['T2'],d['T3'],G)
    # polar-type: is G the inverse of I in incircle? hmm measure |IG|*r
    r=torch.norm(I-d['T1'],dim=-1)
    out['GI_r']=(torch.norm(G-I,dim=-1)*r/(r*r+1e-300)-1).abs()  # G on polar-reciprocal?
    return out

if __name__=='__main__':
    # solve tangential condition in general quads and measure battery
    hits={}
    tot=0
    for nb in range(4):
        g=torch.Generator(device='cpu').manual_seed(nb*7+101)
        cx=1.2+torch.rand(384,generator=g)*1.0
        cy=0.4+torch.rand(384,generator=g)*0.9
        dx=-0.3+torch.rand(384,generator=g)*0.8
        dy=0.5+torch.rand(384,generator=g)*0.9
        params=torch.stack([cx,cy,dx,dy],dim=1).to(dev)
        pts=mkquad_gen_t(params)
        ok=convex_ok_t(pts)
        params=params[ok]
        params,conv=solveg_batch(params,'tang')
        pts=mkquad_gen_t(params)
        ok=convex_ok_t(pts)&conv
        params=params[ok]
        if len(params)<3: continue
        pts=mkquad_gen_t(params)
        d=tang_objs(pts)
        cc=tang_concls(pts,d)
        tot+=len(params)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append(((vv<1e-8).float().mean().item(),vv.median().item()))
    print('TANGENTIAL unconditional battery (n',tot,'):')
    for cn in sorted(hits):
        fr=np.mean([x[0] for x in hits[cn]])
        md=np.mean([x[1] for x in hits[cn]])
        print('  ',cn,'frac %.3f med %.1e'%(fr,md))
