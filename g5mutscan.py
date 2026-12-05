# G5-mutation scan: vary the tangent points on AC (beyond bisector feet)
exec(open('gpu_cs2.py').read().split("if __name__")[0])
import torch,numpy as np

def objs2_t(pts):
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    # constructed points ON line AC
    d['X_EF']=lineX_t(E,F,A,C)      # EF ∩ AC
    d['X_NG']=lineX_t(d['N1'],d['N2'],A,C)  # newton-ish ∩ AC — N1 on AC trivially! skip meaningful? N1 IS on AC. use midEF line instead
    d['X_MF']=lineX_t(d['midEF'],d['midGE'],A,C)  # newton-gauss line ∩ AC — hmm midpoints
    d['X_MI']=lineX_t(MIQ,G,A,C)    # line MG (=OG) ∩ AC
    d['X_TB']=lineX_t(d['Tab'],d['Tcd'],A,C)  # polar of E ∩ AC
    # perpendicular feet on AC from B,D
    def foot(X,l1,l2):
        dd=l2-l1
        dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
        t=((X-l1)*dd).sum(-1,keepdim=True)
        return l1+dd*t
    d['fB']=foot(B,A,C)
    d['fD']=foot(D,A,C)
    # tangent-circle centers for point pairs on AC: through B tangent at Pb, through D tangent at Pd
    def tangcirc_cent(through,tangpt):
        dd2=C-A
        n=torch.stack([-dd2[...,1],dd2[...,0]],dim=-1)
        n=n/(torch.norm(n,dim=-1,keepdim=True)+1e-300)
        v=tangpt-through
        sv=-(v*v).sum(-1,keepdim=True)/(2*(n*v).sum(-1,keepdim=True)+1e-300)
        return tangpt+n*sv
    pairs=[('B1f','D1f'),('X_EF','X_EF'),('X_MI','X_MI'),('X_TB','X_TB'),('fB','fD'),('N1','N1')]
    for pb,pd in pairs:
        nm='OBc_%s%s'%(pb,pd)
        d[nm]=tangcirc_cent(B,d[pd])   # circle through B tangent at point associated to D-side
        d['ODc_%s%s'%(pb,pd)]=tangcirc_cent(D,d[pb])
    return d

def scan_g5mut():
    uc={}
    g=torch.Generator(device='cpu').manual_seed(3)
    init=torch.rand(2048,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(2048,1),init],dim=1).to(dev)
    pts=mkquad_t(ts)
    d=objs2_t(pts)
    O=torch.zeros_like(d['A'])
    print('UNCONDITIONAL O-on-line devs for tangent-point-pair variants:')
    for key in sorted(k for k in d if k.startswith('OBc_')):
        suf=key[4:]
        dv=coldev_t(O,d["OBc_"+suf],d["ODc_"+suf])
        med=dv.median().item()
        print('  pair',suf,'med %.4f'%(med),'frac',round(float((dv<1e-8).float().mean().item()),3))
if __name__=='__main__':
    scan_g5mut()
