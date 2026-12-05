# cross-machine conditional scanner: g3-machine objects in conditions/conclusions
exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def conds8_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G=d['E'],d['F'],d['G']
    Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
    O=torch.zeros_like(A)
    # metric relations among g3 objects
    out['QPeqAB']=torch.norm(P-Q,dim=-1)-torch.norm(B-A,dim=-1)
    out['QPeqCD']=torch.norm(P-Q,dim=-1)-torch.norm(D-C,dim=-1)
    out['QmidAB']=torch.norm(Q-(A+B)/2,dim=-1)-torch.norm(P-(A+B)/2,dim=-1)
    # incidence conditions: Q or P on diagonal lines
    out['QonBD']=coldev_t(Q,B,D)
    out['PonAC']=coldev_t(P,A,C)
    out['QonAC']=coldev_t(Q,A,C)
    out['PQparCD']=cr(P-Q,D-C)/(torch.norm(P-Q,dim=-1)*torch.norm(D-C,dim=-1)+1e-300)
    out['PQparAB']=cr(P-Q,B-A)/(torch.norm(P-Q,dim=-1)*torch.norm(B-A,dim=-1)+1e-300)
    # g5 condition as control
    out['g5par']=cr(d['D1f']-B,d['B1f']-D)/(torch.norm(d['D1f']-B,dim=-1)*torch.norm(d['B1f']-D,dim=-1)+1e-300)
    # combined machine conditions
    out['MNparPQ']=cr(N-M,P-Q)/(torch.norm(N-M,dim=-1)*torch.norm(P-Q,dim=-1)+1e-300)
    return out

def concls8_t(pts,d):
    out=concls_t(pts,d)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G=d['E'],d['F'],d['G']
    Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
    O=torch.zeros_like(A)
    # g3 conclusions: concurrency mutations
    cANQ=circum_t(A,N,Q)
    tA=tangent_at(cANQ,A)
    cBMP=circum_t(B,M,P)
    tB=tangent_at(cBMP,B)
    X=lineX_t(A,A+tA,C,D)
    out['g3X_on_OG']=coldev_t(X,O,G)
    out['g3X_on_EF']=coldev_t(X,E,F)
    out['g3X_on_PQ']=coldev_t(X,P,Q)
    out['ctrl_g3']=d['g3dev']
    # cross incidences
    out['colQPN1']=coldev_t(Q,P,d['N1'])
    out['colQPN2']=coldev_t(Q,P,d['N2'])
    out['colQPmidEF']=coldev_t(Q,P,d['midEF'])
    # Q,P concyc with things
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    out['cycQPMN']=cyc4(Q,P,M,N)
    out['cycQPEF']=cyc4(Q,P,E,F)
    out['cycQPGor']=cyc4(Q,P,G,O)
    return out

def solve8_batch(ts,cname,niter=70):
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        d=g3machine(pts)
        v=conds8_t(pts,d)[cname]
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2);d2=g3machine(p2)
            v2=conds8_t(p2,d2)[cname]
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-22)&(v.abs()>=1e-12)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
        for k,i in enumerate([1,2,3]):
            ts[:,i]=ts[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
    pts=mkquad_t(ts)
    d=g3machine(pts)
    final=conds8_t(pts,d)[cname].abs()
    return ts,final<1e-10

def scan8(cname,uc,B=400,nbatch=5):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*41+13)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts,conv=solve8_batch(ts,cname)
        ts=torch.remainder(ts,2*np.pi)
        ts,_=torch.sort(ts,dim=1)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        ts=ts[good]
        if len(ts)<3: continue
        pts=mkquad_t(ts)
        d=g3machine(pts)
        cc=concls8_t(pts,d)
        tot+=len(ts)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
    ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
    print('cond',cname,'n',tot,'HITS',real,'ctrls',ctrls,flush=True)
    return hits

if __name__=='__main__':
    print('dev',dev,flush=True)
    # uncond baseline for extended battery
    g=torch.Generator(device='cpu').manual_seed(2)
    init=torch.rand(1024,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(1024,1),init],dim=1).to(dev)
    pts=mkquad_t(ts)
    d=g3machine(pts)
    cc=concls8_t(pts,d)
    uc={}
    for cn,v in cc.items():
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        uc[cn]={'frac':(vv<1e-8).float().mean().item()}
    print('uncond fracs nonzero:',{k:round(v['frac'],2) for k,v in uc.items() if v['frac']>0.05},flush=True)
    for cname in sys.argv[1:] or ['QonBD','PonAC','PQparCD','MNparPQ','QPeqCD','g5par']:
        try: scan8(cname,uc)
        except Exception as ex: print('err',cname,str(ex)[:90],flush=True)
