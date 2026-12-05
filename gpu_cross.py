# crossed-quadrilateral scan: vertices circular order A,B,C,D but edges A-C-B-D-A (self-intersecting)
exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np

def mkcross_t(ts):
    pts=mkquad_t(ts)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    # crossed quad vertices in order A,C,B,D
    return torch.stack([A,C,B,D],dim=1)

def scan_crossed(cname,B=384,nbatch=3,seed0=0):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0*37+nb)
        ts2=solve_batch(torch.cat([torch.zeros(B,1),torch.sort(torch.rand(B,3,generator=g)*5.5+0.2,dim=1).values],dim=1).to(dev),cname)
        pts=mkcross_t(ts2)
        cc=concls_t(pts,objs_t(pts))
        d=objs_t(pts)
        magn=torch.stack([torch.norm(d['E'],dim=-1),torch.norm(d['F'],dim=-1)],dim=1).max(1).values
        fin=torch.isfinite(magn)&(magn<40)
        pts2=pts[fin]
        if len(pts2)<5: continue
        cc=concls_t(pts2,objs_t(pts2))
        tot+=len(pts2)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.85 and not k.startswith('ctrl') and k not in ('perpEFOG','colTabTcdG','colTadTbcG','colMIQGO','ctrl_newton')}
    print('XCOND',cname,'n',tot,'HITS',real,flush=True)
    return real

if __name__=='__main__':
    print('dev',dev,'crossed-quad scan',flush=True)
    import sys
    # unconditional first: what is true in ALL crossed cyclic quads
    scan_crossed('ctrl_none' if 'ctrl_none' in globals() else 'parEFAC',nbatch=2)
