# constructed-object metric conditions scanner
exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def conds6_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    out['EFeqAC']=torch.norm(F-E,dim=-1)-torch.norm(C-A,dim=-1)
    out['EFeqBD']=torch.norm(F-E,dim=-1)-torch.norm(D-B,dim=-1)
    out['EGeqFG']=torch.norm(G-E,dim=-1)-torch.norm(F-G,dim=-1)
    out['EGeqAC']=torch.norm(G-E,dim=-1)-torch.norm(C-A,dim=-1)
    out['N1N2eqAC']=torch.norm(d['N2']-d['N1'],dim=-1)-torch.norm(C-A,dim=-1)/2
    out['MIQeqGN1']=torch.norm(MIQ-G,dim=-1)-torch.norm(d['N1']-G,dim=-1)
    out['EGeqGD']=torch.norm(G-E,dim=-1)-torch.norm(D-G,dim=-1)
    out['TabTeq']=torch.norm(d['Tab']-d['Tcd'],dim=-1)-torch.norm(d['Tad']-d['Tbc'],dim=-1)
    # E-midpoint relationships: is G midpoint of something
    out['GmidEF']=torch.norm(G-(E+F)/2,dim=-1)
    out['OmidMN']=torch.norm((d['N1']+d['N2'])/2-torch.zeros_like(d['N1']),dim=-1)
    return out

def scan6(cname,B=400,nbatch=5):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*29+3)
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
            v=conds6_t(pts,d)[cname]
            if (v.abs()<1e-12).all(): break
            h=1e-6
            J=[]
            for i in [1,2,3]:
                t2=ts2.clone();t2[:,i]+=h
                p2=mkquad_t(t2);d2=objs_t(p2)
                v2=conds6_t(p2,d2)[cname]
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
        conv=conds6_t(pts,d)[cname].abs()<1e-10
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        tsr=tsr[good]
        if len(tsr)<3: continue
        pts=mkquad_t(tsr)
        d=objs_t(pts)
        cc=concls_t(pts,d)
        tot+=len(tsr)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    uc=measure_uncond()
    for cname in sys.argv[1:] or sorted(conds6_t(mkquad_t(torch.cat([torch.zeros(1,1),torch.rand(1,3)*5+0.5],dim=1).to(dev)),objs_t(mkquad_t(torch.cat([torch.zeros(1,1),torch.rand(1,3)*5+0.5],dim=1).to(dev)))).keys()):
        try:
            hits,tot=scan6(cname)
            real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
            print('cond',cname,'n',tot,'HITS',real,flush=True)
        except Exception as ex:
            print('err',cname,str(ex)[:80],flush=True)
