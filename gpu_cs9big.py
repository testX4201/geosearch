# mega-battery cross-product conditioned scanner with automated artifact screens
exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys,time

def foot_t(X,l1,l2):
    dd=l2-l1
    dd=dd/(torch.norm(dd,dim=-1,keepdim=True)+1e-300)
    t=((X-l1)*dd).sum(-1,keepdim=True)
    return l1+dd*t

def ratio_on(X,l1,l2):
    return torch.norm(X-l1,dim=-1)/(torch.norm(l2-l1,dim=-1)+1e-300)

def all_conds(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['harm']=la*lc-lb*ld
    out['tang']=la+lc-lb-ld
    def ang(p1,v,p2):
        return torch.atan2(cr(p1-v,p2-v),dt(p1-v,p2-v))
    out['bisA']=ang(B,A,C)-ang(C,A,D)
    out['bisB']=ang(A,B,C)-ang(C,B,D)
    out['bisC']=ang(B,C,A)-ang(A,C,D)
    out['ortho']=dt(C-A,D-B)
    out['parEFAC']=cr(F-E,C-A)
    out['parEFBD']=cr(F-E,D-B)
    out['parN1N2AB']=cr(d['N2']-d['N1'],B-A)
    out['g5par']=cr(d['D1f']-B,d['B1f']-D)/(torch.norm(d['D1f']-B,dim=-1)*torch.norm(d['B1f']-D,dim=-1)+1e-300)
    out['colTabTcdN1']=coldev_t(d['Tab'],d['Tcd'],d['N1'])
    out['colTadTbcN2']=coldev_t(d['Tad'],d['Tbc'],d['N2'])
    out['miqAC']=coldev_t(MIQ,A,C)
    out['miqEF']=coldev_t(MIQ,E,F)
    rB=ratio_on(d['B1f'],A,C);rD=ratio_on(d['D1f'],A,C)
    out['compRatio']=rB+rD-1.0
    out['eqRatio']=rB-rD
    out['ratSides1']=la/lc-lb/ld
    out['ratSides2']=la/lb-lc/ld
    ga=torch.norm(G-A,dim=-1);gc=torch.norm(G-C,dim=-1);gb=torch.norm(G-B,dim=-1);gd=torch.norm(G-D,dim=-1)
    out['ratGsum']=ga/gc+gb/gd-2.0
    out['EFeqAC']=torch.norm(F-E,dim=-1)-torch.norm(C-A,dim=-1)
    out['EFeqBD']=torch.norm(F-E,dim=-1)-torch.norm(D-B,dim=-1)
    out['EGeqAC']=torch.norm(G-E,dim=-1)-torch.norm(C-A,dim=-1)
    out['dGsum']=(torch.norm(G-foot_t(G,A,B),dim=-1)+torch.norm(G-foot_t(G,C,D),dim=-1))-(torch.norm(G-foot_t(G,B,C),dim=-1)+torch.norm(G-foot_t(G,D,A),dim=-1))
    out['dG_ABeqCD']=torch.norm(G-foot_t(G,A,B),dim=-1)-torch.norm(G-foot_t(G,C,D),dim=-1)
    # g3 conditions
    if 'Q' in d:
        Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
        out['QPeqCD']=torch.norm(P-Q,dim=-1)-torch.norm(D-C,dim=-1)
        out['MNparPQ']=cr(N-M,P-Q)/(torch.norm(N-M,dim=-1)*torch.norm(P-Q,dim=-1)+1e-300)
    # mixed angle-metric: bisector + harmonic are separate; equal opposite angles of quad
    out['angAeqC']=ang(B,A,D)-ang(B,C,D)  # zero always (cyclic)! skip — use others
    del out['angAeqC']
    # angle between diagonals equals angle of sides etc
    out['diagAngEqA']=ang(A,C,G)-ang(B,A,D)
    return out

def all_concls(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    O=torch.zeros_like(A)
    for k in ['E','F','Tab','Tcd','Tad','Tbc','B1f','D1f','MIQ','midEF']:
        for k2 in ['N1','N2']:
            out['colO_%s_%s'%(k,k2)]=coldev_t(O,d[k],d[k2])
    out['colB1D1O']=coldev_t(d['B1f'],d['D1f'],O)
    def cyc4(P1,P2,P3,P4):
        cc=circum_t(P1,P2,P3)
        rad=torch.norm(P1-cc,dim=-1)
        return torch.abs(torch.norm(P4-cc,dim=-1)-rad)/(rad+1e-9)
    for nm,i,j in [('Tab',2,3),('Tcd',0,1),('Tad',1,2),('Tbc',0,3)]:
        out['cyc%sG'%nm]=cyc4(pts[...,i,:],pts[...,j,:],G,d[nm])
    lenEF=torch.norm(F-E,dim=-1)+1e-300
    lenOG=torch.norm(G-O,dim=-1)+1e-300
    out['perpEFOG']=dt(F-E,G-O)/(lenEF*lenOG)
    out['colMidEFGN1']=coldev_t(d['midEF'],d['midGE'],d['N1'])
    out['colMidEFGO']=coldev_t(d['midEF'],d['midGE'],O)
    out['colTabTcdO']=coldev_t(d['Tab'],d['Tcd'],O)
    out['colTadTbcO']=coldev_t(d['Tad'],d['Tbc'],O)
    out['colMIQGO']=coldev_t(MIQ,G,O)
    out['ctrl_newton']=coldev_t(d['N1'],d['N2'],(E+F)/2)
    out['ctrl_g5']=coldev_t(O,d['OBc'],d['ODc'])
    # feet concyc
    for src in ['G','MIQ']:
        X=d[src]
        feet=[foot_t(X,l1,l2) for l1,l2 in [(A,B),(B,C),(C,D),(D,A)]]
        out['cycft'+src]=cyc4(*feet)
    # g3 conclusions
    if 'Q' in d:
        Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
        out['ctrl_g3']=d['g3dev']
        cANQ=circum_t(A,N,Q)
        tA=tangent_at(cANQ,A)
        cBMP=circum_t(B,M,P)
        tB=tangent_at(cBMP,B)
        X=lineX_t(A,A+tA,C,D)
        out['g3X_on_OG']=coldev_t(X,O,G)
        out['g3X_on_EF']=coldev_t(X,E,F)
        out['colQPN1']=coldev_t(Q,P,d['N1'])
        out['colQPN2']=coldev_t(Q,P,d['N2'])
    return out

def solve9_batch(ts,cname,niter=70):
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        d=g3machine(pts)
        v=all_conds(pts,d)[cname]
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2);d2=g3machine(p2)
            v2=all_conds(p2,d2)[cname]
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
    final=all_conds(pts,d)[cname].abs()
    return ts,final<1e-10

def scan9(cname,uc,B=384,nbatch=24,seedbase=0):
    hits={}
    tot=0
    degenerate=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seedbase+nb*41+13)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts,conv=solve9_batch(ts,cname)
        ts=torch.remainder(ts,2*np.pi)
        ts,_=torch.sort(ts,dim=1)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        ts=ts[good]
        if len(ts)<3: continue
        pts=mkquad_t(ts)
        d=g3machine(pts)
        # degeneracy screens: exclude if E/F/G huge (trapezoid branches) or objects blown up
        magn=torch.stack([torch.norm(d['E'],dim=-1),torch.norm(d['F'],dim=-1),torch.norm(d['Tab'],dim=-1)],dim=1).max(1).values
        finite=torch.isfinite(magn)&(magn<40)
        # symmetry collapse screen: skip batch-level flagging, record frac
        pts=pts[finite]
        if len(pts)<3:
            degenerate+=len(ts)
            continue
        d=g3machine(pts)
        cc=all_concls(pts,d)
        tot+=len(pts)
        degenerate+=int((~finite).sum().item())
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
    ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
    print('cond',cname,'n',tot,'degen',degenerate,'HITS',real,'ctrls',ctrls,flush=True)
    return real

if __name__=='__main__':
    print('dev',dev,flush=True)
    g=torch.Generator(device='cpu').manual_seed(2)
    init=torch.rand(1024,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(1024,1),init],dim=1).to(dev)
    pts=mkquad_t(ts)
    d=g3machine(pts)
    cc=all_concls(pts,d)
    uc={}
    for cn,v in cc.items():
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        uc[cn]={'frac':(vv<1e-8).float().mean().item()}
    condlist=sorted(all_conds(pts,d).keys())
    print('scanning',len(condlist),'conditions:',condlist,flush=True)
    for cname in condlist:
        try: scan9(cname,uc)
        except Exception as ex: print('err',cname,str(ex)[:90],flush=True)
