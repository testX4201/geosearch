# angle-equality conclusion scanner: under conditions, do constructed angle-pairs equal?
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def angdev(p1,v,p2):
    return torch.atan2(cr(p1-v,p2-v),dt(p1-v,p2-v))

def ang_concls(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    # angles subtended at G/E/F/MIQ between vertex pairs
    # equality: angle AGB = angle CGD? always vertical — skip trivial
    # MIQ subtensions: angle AMB = angle CMD? (spiral center structure — classical yes trivially)
    out['angM_AB_CD']=(angdev(A,MIQ,B)-angdev(C,MIQ,D)).abs()
    # subtension equalities at O — trivial (arcs) skip
    # angle between tangent lines and constructed lines
    # angle GE makes with GA vs GD
    out['angG_EGA_DGE']=(angdev(E,G,A)-angdev(D,G,E)).abs()
    # equalities involving B1f/D1f: angle subtended at feet
    out['ang_B1f']=(angdev(B,d['B1f'],D)-angdev(A,d['D1f'],C)).abs()
    # MIQ angle with EF vs AC
    out['angM_EF_AC']=(angdev(E,MIQ,F)-angdev(A,MIQ,C)).abs()
    # tangent-chord style: angle TabAB vs TcdCD
    out['angT_AB_CD']=(angdev(A,d['Tab'],B)-angdev(C,d['Tcd'],D)).abs()
    # angles diagonal midpoints subtend
    out['angN1_AB_CD']=(angdev(A,d['N1'],B)-angdev(C,d['N1'],D)).abs()
    return out

def ang_uncond(nq=1024):
    g=torch.Generator(device='cpu').manual_seed(5)
    init=torch.rand(nq,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(nq,1),init],dim=1).to(dev)
    pts=mkquad_t(ts)
    d=objs_t(pts)
    cc=ang_concls(pts,d)
    res={}
    for cn,v in cc.items():
        vv=torch.nan_to_num(torch.remainder(v,np.pi),nan=9.0).abs()
        vv=torch.minimum(vv,np.pi-vv)
        res[cn]={'frac':(vv<1e-8).float().mean().item(),'med':vv.median().item()}
    return res



def scan_ang(cname,B=384,nbatch=4):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*17+31)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts,conv=solve_batch(ts,cname)
        ts=torch.remainder(ts,2*np.pi)
        ts,_=torch.sort(ts,dim=1)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        ts=ts[good]
        if len(ts)<3: continue
        pts=mkquad_t(ts)
        # degeneracy cap
        d=objs_t(pts)
        magn=torch.stack([torch.norm(d['E'],dim=-1),torch.norm(d['F'],dim=-1)],dim=1).max(1).values
        finite=torch.isfinite(magn)&(magn<40)
        pts=pts[finite]
        if len(pts)<3: continue
        d=objs_t(pts)
        cc=ang_concls(pts,d)
        tot+=len(pts)
        for cn,v in cc.items():
            vv=torch.nan_to_num(torch.remainder(v,np.pi),nan=9.0).abs()
            vv=torch.minimum(vv,np.pi-vv)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

def run_all():
    uc=ang_uncond()
    conds=['harm','tang','ortho','bisA','bisB','parEFAC','g5par','compRatio','ratSides1','miqEF','colTabTcdN1']
    for cname in conds:
        try:
            hits,tot=scan_ang(cname)
            real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1}
            print('cond',cname,'n',tot,'ANGLE-HITS',real,flush=True)
        except Exception as ex:
            print('err',cname,str(ex)[:80],flush=True)

if __name__=='__main__':
    run_all()
