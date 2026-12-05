# vary the CONDITION in the 2021G5 machine (construction fixed: bisector feet + tangent circles)
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def g5_conds(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    B1,D1=d['B1f'],d['D1f']
    # original: BD1 parallel DB1
    out['par']=cr(D1-B,B1-D)/(torch.norm(D1-B,dim=-1)*torch.norm(B1-D,dim=-1)+1e-300)
    # perpendicular instead
    out['perp']=dt(D1-B,B1-D)/(torch.norm(D1-B,dim=-1)*torch.norm(B1-D,dim=-1)+1e-300)
    # intersection of BD1,DB1 lies on AC
    X=lineX_t(B,D1,D,B1)
    out['XonAC']=coldev_t(X,A,C)
    out['XonBD']=coldev_t(X,B,D)
    out['XonOG']=coldev_t(X,torch.zeros_like(A),d['G'])
    # BD1 = DB1 length equality
    out['eqlen']=torch.norm(D1-B,dim=-1)-torch.norm(B1-D,dim=-1)
    # BD1 parallel AB/CD variants
    out['parAB']=cr(D1-B,B-A)/(torch.norm(D1-B,dim=-1)*torch.norm(B-A,dim=-1)+1e-300)
    out['parCD']=cr(D1-B,D-C)/(torch.norm(D1-B,dim=-1)*torch.norm(D-C,dim=-1)+1e-300)
    # angle equality: BD1 makes with BD equals DB1 makes with DB
    out['angsym']=torch.atan2(cr(D1-B,d['G']-B),dt(D1-B,d['G']-B))-torch.atan2(cr(B1-D,d['G']-D),dt(B1-D,d['G']-D))
    return out

def g5_concls(pts,d):
    out={}
    O=torch.zeros_like(d['A'])
    out['ctrl_g5']=coldev_t(O,d['OBc'],d['ODc'])
    # variations on conclusion: centers line passes through other points
    out['centG']=coldev_t(d['G'],d['OBc'],d['ODc'])
    out['centN1']=coldev_t(d['N1'],d['OBc'],d['ODc'])
    out['centMIQ']=coldev_t(d['MIQ'],d['OBc'],d['ODc'])
    out['centB1D1perp']=dt(d['ODc']-d['OBc'],d['D1f']-d['B1f'])/(torch.norm(d['ODc']-d['OBc'],dim=-1)*torch.norm(d['D1f']-d['B1f'],dim=-1)+1e-300)
    # circles orthogonal?
    return out

def scan_g5cond(cname,B=384,nbatch=4):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*23+77)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts2=ts.clone()
        for it in range(70):
            pts=mkquad_t(ts2)
            d=objs_t(pts)
            v=g5_conds(pts,d)[cname]
            if (v.abs()<1e-12).all(): break
            h=1e-6
            J=[]
            for i in [1,2,3]:
                t2=ts2.clone();t2[:,i]+=h
                p2=mkquad_t(t2);d2=objs_t(p2)
                v2=g5_conds(p2,d2)[cname]
                J.append((v2-v)/h)
            J=torch.stack(J,dim=1)
            JJ=(J*J).sum(1)
            act=(JJ>1e-22)&(v.abs()>=1e-12)
            scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
            dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
            for k,i in enumerate([1,2,3]):
                ts2[:,i]=ts2[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
        pts=mkquad_t(ts2)
        d=objs_t(pts)
        conv=g5_conds(pts,d)[cname].abs()<1e-10
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        tsr=tsr[good]
        if len(tsr)<3: continue
        pts=mkquad_t(tsr)
        d=objs_t(pts)
        cc=g5_concls(pts,d)
        tot+=len(tsr)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    # validate positive control: par should give ctrl_g5
    for cname in sys.argv[1:] or ['par','perp','XonAC','XonBD','eqlen','parAB','parCD','angsym']:
        hits,tot=scan_g5cond(cname)
        summ={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.5}
        print('cond',cname,'n',tot,'hits(>0.5)',summ,flush=True)
