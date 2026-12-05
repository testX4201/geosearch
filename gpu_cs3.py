# conjunction scanner: pairs of conditions solved jointly
exec(open('gpu_cs2.py').read().split("if "+"__name"+"__")[0])
import torch, numpy as np

def solve2_batch(ts,c1,c2,niter=90):
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cs=conds_t(pts,d)
        v=torch.stack([cs[c1],cs[c2]],dim=1)  # (B,2)
        if (v.abs()<1e-12).all(1).all(): break
        h=1e-6
        J=torch.zeros(ts.shape[0],2,3,device=ts.device)
        for i in range(3):
            t2=ts.clone();t2[:,i+1]+=h
            p2=mkquad_t(t2);d2=objs_t(p2)
            cs2=conds_t(p2,d2)
            J[:,0,i]=(cs2[c1]-cs[c1])/h
            J[:,1,i]=(cs2[c2]-cs[c2])/h
        # least squares step: dt = -J^+ v  (per batch)
        act=(v.abs()>=1e-12).any(1)
        dt=torch.zeros_like(ts[:,1:4])
        # solve J dt = -v in lstsq sense per batch element
        sol=torch.linalg.lstsq(J[act],v[act].unsqueeze(-1)).solution.squeeze(-1)
        dt[act]=-sol
        dt=torch.clamp(dt,-0.4,0.4)
        ts[:,1:4]=ts[:,1:4]+dt
    pts=mkquad_t(ts)
    d=objs_t(pts)
    cs=conds_t(pts,d)
    final=torch.stack([cs[c1].abs(),cs[c2].abs()],dim=1).max(1).values
    return ts,final<1e-10

def scan2_gpu(c1,c2,uc,B=512,seed0=0,nbatch=6):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0+nb)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*torch.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts,conv=solve2_batch(ts,c1,c2)
        ts=torch.remainder(ts,2*np.pi)
        ts,_=torch.sort(ts,dim=1)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        ts=ts[good]
        if len(ts)<4: continue
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cc=concls_t(pts,d)
        tot+=len(ts)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            frac=(vv<1e-8).float().mean().item()
            hits.setdefault(cn,[]).append(frac)
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
    ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
    print('conj',c1,'+',c2,'n',tot,'HITS',real,'ctrls',ctrls,flush=True)
    return real,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    uc=measure_uncond()
    pairs=[('harm','ortho'),('harm','bisA'),('tang','ortho'),('tang','bisA'),('g5par','ortho'),('g5par','bisA'),('ortho','bisA'),('harm','parEFAC'),('tang','parEFBD')]
    for c1,c2 in pairs:
        try: scan2_gpu(c1,c2,uc)
        except Exception as ex: print('conj',c1,c2,'ERR',str(ex)[:100],flush=True)
