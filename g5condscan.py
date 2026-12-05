exec(open("gpu_cs2.py").read().split("if "+"__name"+"__")[0])
def objs2_t(pts):
    d=objs_t(pts)
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    # constructed points ON line AC
    d['X_EF']=lineX_t(E,F,A,C)      # EF ∩ AC
    d['X_NG']=lineX_t(d['N1'],d['N2'],A,C)  # newton-ish ∩ AC — N1 on AC trivially! skip meaningful? N1 IS on AC. use midEF line instead
    d['X_MF']=lineX_t(d['midEF'],d['midGE'],A,C)  # newton-gauss line ∩ AC — hmm midpoints
    d['X_MI']=lineX_t(MIQ,G,A,C)    # line MG (=OG) ∩ AC
    d['X_TB']=lineX_t(d['Tab'],d['Tcd'],A,C)  # polar of E ∩ AC
    # perpendicular feet on AC from B,D
    def foot(X,l1,l2):
        dd=l2-l1
        dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
        t=((X-l1)*dd).sum(-1,keepdim=True)
        return l1+dd*t
    d['fB']=foot(B,A,C)
    d['fD']=foot(D,A,C)
    # tangent-circle centers for point pairs on AC: through B tangent at Pb, through D tangent at Pd
    def tangcirc_cent(through,tangpt):
        dd2=C-A
        n=torch.stack([-dd2[...,1],dd2[...,0]],dim=-1)
        n=n/(torch.norm(n,dim=-1,keepdim=True)+1e-300)
        v=tangpt-through
        sv=-(v*v).sum(-1,keepdim=True)/(2*(n*v).sum(-1,keepdim=True)+1e-300)
        return tangpt+n*sv
    pairs=[('B1f','D1f'),('X_EF','X_EF'),('X_MI','X_MI'),('X_TB','X_TB'),('fB','fD'),('N1','N1')]
    for pb,pd in pairs:
        nm='OBc_%s%s'%(pb,pd)
        d[nm]=tangcirc_cent(B,d[pd])   # circle through B tangent at point associated to D-side
        d['ODc_%s%s'%(pb,pd)]=tangcirc_cent(D,d[pb])
    return d


# conditional g5-mutation scan: for each tangent-point pair, scan parallelism-type conditions for O-on-line conclusion
import torch,numpy as np,sys

def conds2_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    # parallelism variants connecting tangent point pairs to opposite vertices
    for pb,pd in [('B1f','D1f'),('X_EF','X_EF'),('X_MI','X_MI'),('fB','fD'),('X_TB','X_TB')]:
        suf='%s%s'%(pb,pd)
        out['parB%s_D%s'%(pd,pb)]=cr(d[pd]-B,d[pb]-D)/(torch.norm(d[pd]-B,dim=-1)*torch.norm(d[pb]-D,dim=-1)+1e-300)
    return out

def scan_pair(cname,pairname,ucfrac,B=400,nbatch=5):
    hits=[]
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*17+5)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        # custom solve using conds2 residuals — adapt solve_batch by monkeypatching
        ts2=ts.clone()
        ok=False
        for it in range(70):
            pts=mkquad_t(ts2)
            d=objs2_t(pts)
            v=conds2_t(pts,d)[cname]
            if (v.abs()<1e-12).all(): ok=True;break
            h=1e-6
            J=[]
            for i in [1,2,3]:
                t2=ts2.clone();t2[:,i]+=h
                p2=mkquad_t(t2);d2=objs2_t(p2)
                v2=conds2_t(p2,d2)[cname]
                J.append((v2-v)/h)
            J=torch.stack(J,dim=1)
            JJ=(J*J).sum(1)
            act=(JJ>1e-22)&(v.abs()>=1e-12)
            scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
            dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
            for k,i in enumerate([1,2,3]):
                ts2[:,i]=ts2[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
        pts=mkquad_t(ts2)
        d=objs2_t(pts)
        final=conds2_t(pts,d)[cname].abs()
        conv=final<1e-10
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        idx=torch.nonzero(good).squeeze(1)
        if len(idx)<3: continue
        pts=mkquad_t(tsr[idx])
        d=objs2_t(pts)
        O=torch.zeros_like(d['A'])
        dv=coldev_t(O,d['OBc_'+pairname],d['ODc_'+pairname])
        frac=(torch.nan_to_num(dv.abs(),nan=9.0)<1e-8).float().mean().item()
        hits.append(frac)
        tot+=len(idx)
    return hits,tot

if __name__=='__main__':
    combos=[]
    for pair in ['X_EFX_EF','X_MIX_MI','fBfD','X_TBX_TB']:
        for cond in ['parB%s_D%s'%('X_EF','X_EF'),'parB%s_D%s'%('X_MI','X_MI'),'parB%s_D%s'%('fB','fD'),'parB%s_D%s'%('X_TB','X_TB'),'parBD1f_DB1f' if False else 'parB%s_D%s'%('D1f','B1f')]:
            combos.append((cond,pair))
    print('scanning',len(combos),'combos',flush=True)
    for cond,pair in combos:
        try:
            hits,tot=scan_pair(cond,pair,0)
            m=float(np.mean(hits)) if hits else 0
            if m>0.5: print('HIT cond',cond,'pair',pair,'frac %.2f'%m,'n',tot,flush=True)
            else: print('nil cond',cond,'pair',pair,'%.2f'%m,'n',tot,flush=True)
        except Exception as ex:
            print('err',cond,pair,str(ex)[:80],flush=True)
