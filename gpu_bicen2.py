# conditional scan inside bicentric family: solve tang+extra jointly, measure incenter battery
exec(open("gpu_bicen.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def extra_conds(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    I=d['I']
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['ortho']=dt(C-A,D-B)
    out['harm']=la*lc-lb*ld  # bicentric+harmonic
    out['bisA']=torch.atan2(cr(B-A,C-A),dt(B-A,C-A))-torch.atan2(cr(C-A,D-A),dt(C-A,D-A))
    out['parEFAC']=cr(F-E,C-A)
    out['g5par']=cr(d['D1f']-B,d['B1f']-D)/(torch.norm(d['D1f']-B,dim=-1)*torch.norm(d['B1f']-D,dim=-1)+1e-300)
    out['IeqG']=torch.norm(I-G,dim=-1)-torch.norm(I-O,dim=-1)*0  # |IG|zero impossible mostly — use position conditions
    del out['IeqG']
    out['IonMN']=coldev_t(I,d['midEF'],d['midGE'])
    out['OIeqR']=torch.norm(I-O,dim=-1)-(1.0-0.5)  # arbitrary metric — skip-like
    del out['OIeqR']
    # touchpoint square-ish: T1T2T3T4 cyclic always (on incircle!) — instead: touchpoint quad is square?
    out['teq']=torch.norm(d['T2']-d['T1'],dim=-1)-torch.norm(d['T3']-d['T2'],dim=-1)
    out['ratSides']=la/lc-lb/ld
    out['diagAng']=torch.atan2(cr(C-A,D-B),dt(C-A,D-B))-np.pi/3
    return out

def solve2_bicen(ts,cname,niter=90):
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
        v1=la+lc-lb-ld
        d=bicen_objs(pts)
        v2=extra_conds(pts,d)[cname]
        done=(v1.abs()<1e-12)&(v2.abs()<1e-12)
        if done.all(): break
        h=1e-6
        J=torch.zeros(ts.shape[0],2,3,device=ts.device)
        for i in range(3):
            t2=ts.clone();t2[:,i+1]+=h
            p2=mkquad_t(t2)
            A2,B2,C2,D2=p2[:,0],p2[:,1],p2[:,2],p2[:,3]
            la2=torch.norm(B2-A2,dim=-1);lb2=torch.norm(C2-B2,dim=-1);lc2=torch.norm(D2-C2,dim=-1);ld2=torch.norm(A2-D2,dim=-1)
            w1=la2+lc2-lb2-ld2
            d2=bicen_objs(p2)
            w2=extra_conds(p2,d2)[cname]
            J[:,0,i]=(w1-v1)/h
            J[:,1,i]=(w2-v2)/h
        act=~done
        vv=torch.stack([v1,v2],dim=1)
        try:
            sol=torch.linalg.lstsq(J[act],vv[act].unsqueeze(-1)).solution.squeeze(-1)
        except Exception:
            break
        dt=torch.zeros(ts.shape[0],3,device=ts.device)
        dt[act]=-sol
        dt=torch.clamp(dt,-0.4,0.4)
        ts[:,1:4]=ts[:,1:4]+dt
    pts=mkquad_t(ts)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    v1=(la+lc-lb-ld).abs()
    d=bicen_objs(pts)
    v2=extra_conds(pts,d)[cname].abs()
    conv=(v1<1e-10)&(v2<1e-10)
    return ts,conv

def scan_bicen(cname,B=384,nbatch=4):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*11+200)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts,conv=solve2_bicen(ts,cname)
        ts=torch.remainder(ts,2*np.pi)
        ts,_=torch.sort(ts,dim=1)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        ts=ts[good]
        if len(ts)<3: continue
        pts=mkquad_t(ts)
        d=bicen_objs(pts)
        cc=bicen_concls(pts,d)
        # also scan extra conclusion battery cs2-style
        cc2=concls_t(pts,d)
        cc.update(cc2)
        tot+=len(ts)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    # bicentric unconditional baseline for filtering
    ts=torch.zeros(500,4,device=dev)
    g=torch.Generator(device='cpu').manual_seed(4)
    init=torch.rand(500,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(500,1),init],dim=1).to(dev)
    ts,conv=solve_bicentric(ts)
    ts=torch.remainder(ts,2*np.pi);ts,_=torch.sort(ts,dim=1)
    gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
    ts=ts[conv&(gaps>0.15)]
    pts=mkquad_t(ts)
    d=bicen_objs(pts)
    cc=bicen_concls(pts,d)
    cc2=concls_t(pts,d)
    cc.update(cc2)
    ub={}
    for cn,v in cc.items():
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        ub[cn]=(vv<1e-8).float().mean().item()
    for cname in sys.argv[1:] or ['ortho','harm','bisA','parEFAC','g5par','IonMN','teq','ratSides','diagAng']:
        try:
            hits,tot=scan_bicen(cname)
            real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and ub.get(k,0)<0.1 and not k.startswith('ctrl')}
            print('bicen+',cname,'n',tot,'HITS',real,flush=True)
        except Exception as ex:
            print('err',cname,str(ex)[:90],flush=True)
