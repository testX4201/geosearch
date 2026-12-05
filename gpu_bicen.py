# bicentric scanner: cyclic+tangential quads, incenter/touchpoint objects
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def solve_bicentric(ts,niter=80):
    # solve tang condition (cyclic automatic — angles parametrize circle)
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
        v=la+lc-lb-ld
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2)
            A2,B2,C2,D2=p2[:,0],p2[:,1],p2[:,2],p2[:,3]
            la2=torch.norm(B2-A2,dim=-1);lb2=torch.norm(C2-B2,dim=-1);lc2=torch.norm(D2-C2,dim=-1);ld2=torch.norm(A2-D2,dim=-1)
            v2=la2+lc2-lb2-ld2
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-22)&(v.abs()>=1e-12)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
        for k,i in enumerate([1,2,3]):
            ts[:,i]=ts[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
    pts=mkquad_t(ts)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    final=(la+lc-lb-ld).abs()
    return ts,final<1e-10

def bicen_objs(pts):
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    # incenter: intersection of angle bisectors; for tangential quad they concur
    # bisector at A: direction uAB+uAD
    def bisect_line(V,P1,P2):
        u1=(P1-V)/(torch.norm(P1-V,dim=-1,keepdim=True)+1e-300)
        u2=(P2-V)/(torch.norm(P2-V,dim=-1,keepdim=True)+1e-300)
        return V,V+u1+u2
    l1a,l1b=bisect_line(A,B,D)
    l2a,l2b=bisect_line(B,C,A)
    I=lineX_t(l1a,l1b,l2a,l2b)
    d['I']=I
    # touchpoints: foot from I to sides
    def foot(X,l1,l2):
        dd=l2-l1
        dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
        t=((X-l1)*dd).sum(-1,keepdim=True)
        return l1+dd*t
    for nm,l1,l2 in [('T1',A,B),('T2',B,C),('T3',C,D),('T4',D,A)]:
        d[nm]=foot(I,l1,l2)
    return d

def bicen_concls(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    I=d['I']
    # classical controls: I on Newton line? I,G relations
    out['colIGN1']=coldev_t(I,G,d['N1'])
    out['colION1N2']=coldev_t(I,d['N1'],d['N2'])
    # bicentric classical: O,I,G collinear? hmm — unknown, measure
    out['colOIG']=coldev_t(O,I,G)
    # touchpoint concyc with diagonal points
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    out['cycT1T3G']=cyc4(d['T1'],d['T3'],G,I)
    out['cycT2T4G']=cyc4(d['T2'],d['T4'],G,I)
    # touchpoint diagonal collinearities — classical Newton theorem: T1T3 and T2T4 pass through G?
    out['colT1T3G']=coldev_t(d['T1'],d['T3'],G)
    out['colT2T4G']=coldev_t(d['T2'],d['T4'],G)
    # incenter-circumcenter distance relations
    out['OIline']=coldev_t(O,I,d['midEF'])
    # touchpoint quad properties: T1T3 perp T2T4?
    out['perpT13T24']=dt(d['T3']-d['T1'],d['T4']-d['T2'])/(torch.norm(d['T3']-d['T1'],dim=-1)*torch.norm(d['T4']-d['T2'],dim=-1)+1e-300)
    # opposite touchpoint connectors bisect?
    out['T13midEqG']=torch.norm((d['T1']+d['T3'])/2-G,dim=-1)
    # I equidistant diagonal endpoints relations
    out['IeqBD']=torch.norm(I-B,dim=-1)-torch.norm(I-D,dim=-1)
    out['IeqAC']=torch.norm(I-A,dim=-1)-torch.norm(I-C,dim=-1)
    # touchpoint-E/F incidences
    out['colT1T2E']=coldev_t(d['T1'],d['T2'],E)
    out['colT1T4F']=coldev_t(d['T1'],d['T4'],F)
    # MIQ-I relations
    out['colMIQIO']=coldev_t(MIQ,I,O)
    out['MIQeqI']=torch.norm(MIQ-I,dim=-1)
    return out

if __name__=='__main__':
    print('dev',dev,flush=True)
    ts=torch.zeros(600,4,device=dev)
    g=torch.Generator(device='cpu').manual_seed(4)
    init=torch.rand(600,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(600,1),init],dim=1).to(dev)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[gaps>0.2]
    ts,conv=solve_bicentric(ts)
    ts=torch.remainder(ts,2*np.pi);ts,_=torch.sort(ts,dim=1)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[conv&(gaps>0.15)]
    print('bicentric solutions',len(ts))
    pts=mkquad_t(ts)
    d=bicen_objs(pts)
    cc=bicen_concls(pts,d)
    print('BICENTRIC unconditional battery:')
    for cn,v in sorted(cc.items()):
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        print('  ',cn,'frac %.3f med %.1e'%((vv<1e-8).float().mean().item(),vv.median().item()))
