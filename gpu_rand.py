# random-algebraic-condition volume scan: user directive "speed and luck"
exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys,time

def primitives(pts,d):
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    prims=[]
    prims.append(la*lc-lb*ld)  # harm
    prims.append(la+lc-lb-ld)  # tang
    prims.append(dt(C-A,D-B))  # ortho
    prims.append(cr(F-E,C-A)/(torch.norm(F-E,dim=-1)+1e-300))  # parEFAC normd
    prims.append(cr(F-E,D-B)/(torch.norm(F-E,dim=-1)+1e-300))
    prims.append(torch.norm(F-E,dim=-1)-torch.norm(C-A,dim=-1))
    ga=torch.norm(G-A,dim=-1);gc=torch.norm(G-C,dim=-1);gb=torch.norm(G-B,dim=-1);gd=torch.norm(G-D,dim=-1)
    prims.append(ga/gc-gb/gd)
    prims.append(ga/gc+gb/gd-2)
    prims.append(cr(d['D1f']-B,d['B1f']-D)/(torch.norm(d['D1f']-B,dim=-1)*torch.norm(d['B1f']-D,dim=-1)+1e-300))  # g5par
    def ang(p1,v,p2):
        return torch.atan2(cr(p1-v,p2-v),dt(p1-v,p2-v))
    prims.append(ang(B,A,C)-ang(C,A,D))
    prims.append(coldev_t(d['Tab'],d['Tcd'],d['N1']))
    return torch.stack(prims,dim=1)  # (B,nprims)

def scan_random(ncond=40,B=384,nbatch=3,seed0=0):
    rg=np.random.RandomState(seed0)
    results=[]
    for nc in range(ncond):
        w=rg.randn(11)
        w[np.abs(w)<0.4]=0  # sparse random combination
        if np.all(w==0): w[rg.randint(11)]=1.0
        wt=torch.tensor(w,device=dev)
        hits={}
        tot=0
        for nb in range(nbatch):
            g=torch.Generator(device='cpu').manual_seed(seed0*100+nc*7+nb)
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
                pr=primitives(pts,d)
                v=(pr*wt).sum(1)
                if (v.abs()<1e-12).all(): break
                h=1e-6
                J=[]
                for i in [1,2,3]:
                    t2=ts2.clone();t2[:,i]+=h
                    p2=mkquad_t(t2);d2=objs_t(p2)
                    pr2=primitives(p2,d2)
                    v2=(pr2*wt).sum(1)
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
            pr=primitives(pts,d)
            final=((pr*wt).sum(1)).abs()
            conv=final<1e-10
            tsr=torch.remainder(ts2,2*np.pi)
            tsr,_=torch.sort(tsr,dim=1)
            gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
            good=conv&(gaps>0.15)
            tsr=tsr[good]
            if len(tsr)<3: continue
            pts=mkquad_t(tsr)
            d=objs_t(pts)
            # degeneracy cap
            magn=torch.stack([torch.norm(d['E'],dim=-1),torch.norm(d['F'],dim=-1)],dim=1).max(1).values
            finite=torch.isfinite(magn)&(magn<40)
            pts=pts[finite]
            if len(pts)<3: continue
            d=objs_t(pts)
            cc=concls_t(pts,d)
            tot+=len(pts)
            for cn,v in cc.items():
                vv=torch.nan_to_num(v.abs(),nan=9.0)
                hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
        real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.85 and not k.startswith('ctrl') and k not in ('perpEFOG','colTabTcdG','colTadTbcG','colMIQGO','ctrl_newton')}
        if real:
            print('RANDHIT w',np.round(w,2),'n',tot,real,flush=True)
            results.append((w,real,tot))
    return results

if __name__=='__main__':
    print('dev',dev,'random-condition volume scan',flush=True)
    scan_random(ncond=60)
    print('done',flush=True)
