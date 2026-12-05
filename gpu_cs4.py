# depth-2 metric battery: perpendicular feet chains
exec(open('gpu_cs2.py').read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def foot_t(X,l1,l2):
    dd=l2-l1
    dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
    t=((X-l1)*dd).sum(-1,keepdim=True)
    return l1+dd*t

def objs3_t(pts):
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    sides=[(A,B,'AB'),(B,C,'BC'),(C,D,'CD'),(D,A,'DA')]
    for src in ['E','F','G','N1','N2','MIQ']:
        X=d[src]
        for l1,l2,nm in sides:
            d['ft%s_%s'%(src,nm)]=foot_t(X,l1,l2)
    return d

def conds3_t(pts,d):
    out={}
    # foot coincidence conditions: foot from G on AB coincides foot from G on CD etc (metric-free incidence-ish)
    out['ftG_ABCD']=torch.norm(d['ftG_AB']-d['ftG_CD'],dim=-1)
    out['ftG_BCDA']=torch.norm(d['ftG_BC']-d['ftG_DA'],dim=-1)
    # foot on side coincides with vertex-projection structures: midpoint of side?
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    out['ftG_midAB']=torch.norm(d['ftG_AB']-(A+B)/2,dim=-1)
    out['ftG_midCD']=torch.norm(d['ftG_CD']-(C+D)/2,dim=-1)
    # distances from G to sides: equal opposite
    def dist_side(X,l1,l2):
        return torch.norm(X-foot_t(X,l1,l2),dim=-1)
    out['dG_ABeqCD']=dist_side(d['G'],A,B)-dist_side(d['G'],C,D)
    out['dG_BCeqDA']=dist_side(d['G'],B,C)-dist_side(d['G'],D,A)
    out['dG_sum']=dist_side(d['G'],A,B)+dist_side(d['G'],C,D)-dist_side(d['G'],B,C)-dist_side(d['G'],D,A)
    return out

def concls3_t(pts,d):
    out={}
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    # feet of G concyclic (4 feet)
    out['cyc_ftG']=cyc4(d['ftG_AB'],d['ftG_BC'],d['ftG_CD'],d['ftG_DA'])
    out['cyc_ftE']=cyc4(d['ftE_AB'],d['ftE_BC'],d['ftE_CD'],d['ftE_DA'])
    out['cyc_ftF']=cyc4(d['ftF_AB'],d['ftF_BC'],d['ftF_CD'],d['ftF_DA'])
    out['cyc_ftMIQ']=cyc4(d['ftMIQ_AB'],d['ftMIQ_BC'],d['ftMIQ_CD'],d['ftMIQ_DA'])
    # feet collinearities: opposite feet with center
    O=torch.zeros_like(d['A'])
    for src in ['G','E','F','MIQ']:
        out['colft%s_ABCD'%src]=coldev_t(d['ft%s_AB'%src],d['ft%s_CD'%src],d[src])
        out['colft%s_BCDA'%src]=coldev_t(d['ft%s_BC'%src],d['ft%s_DA'%src],d[src])
    # foot-circle centers relationships
    out['colftGO']=coldev_t(d['ftG_AB'],d['ftG_CD'],O)
    return out

def measure_uncond3(nq=1024):
    g=torch.Generator(device='cpu').manual_seed(2)
    init=torch.rand(nq,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(nq,1),init],dim=1).to(dev)
    pts=mkquad_t(ts);d=objs3_t(pts);cc=concls3_t(pts,d)
    res={}
    for cn,v in cc.items():
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        res[cn]={'frac':(vv<1e-8).float().mean().item(),'med':vv.median().item()}
    return res

def scan3(cname,B=400,nbatch=5):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*31+7)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts2=ts.clone()
        for it in range(70):
            pts=mkquad_t(ts2)
            d=objs3_t(pts)
            v=conds3_t(pts,d)[cname]
            if (v.abs()<1e-12).all(): break
            h=1e-6
            J=[]
            for i in [1,2,3]:
                t2=ts2.clone();t2[:,i]+=h
                p2=mkquad_t(t2);d2=objs3_t(p2)
                v2=conds3_t(p2,d2)[cname]
                J.append((v2-v)/h)
            J=torch.stack(J,dim=1)
            JJ=(J*J).sum(1)
            act=(JJ>1e-22)&(v.abs()>=1e-12)
            scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
            dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
            for k,i in enumerate([1,2,3]):
                ts2[:,i]=ts2[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
        pts=mkquad_t(ts2)
        d=objs3_t(pts)
        conv=conds3_t(pts,d)[cname].abs()<1e-10
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        tsr=tsr[good]
        if len(tsr)<3: continue
        pts=mkquad_t(tsr)
        d=objs3_t(pts)
        cc=concls3_t(pts,d)
        tot+=len(tsr)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    uc=measure_uncond3()
    print('UNCOND:',{k:'%.2f/%.1e'%(v['frac'],v['med']) for k,v in sorted(uc.items())},flush=True)
    for cname in sys.argv[1:] or ['ftG_ABCD','ftG_midAB','dG_ABeqCD','dG_sum','ftG_midCD']:
        hits,tot=scan3(cname)
        real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1}
        print('cond',cname,'n',tot,'HITS',real,flush=True)
