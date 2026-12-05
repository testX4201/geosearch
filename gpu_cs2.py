# GPU conditioned-problem scanner v2 — clean rewrite
import torch, numpy as np, sys, time, json
dev='cuda' if torch.cuda.is_available() else 'cpu'
torch.set_default_dtype(torch.float64)

def mkquad_t(ts):
    return torch.stack([torch.cos(ts),torch.sin(ts)],dim=-1)

def cr(a,b): return a[...,0]*b[...,1]-a[...,1]*b[...,0]
def dt(a,b): return (a*b).sum(-1)

def lineX_t(P1,P2,P3,P4):
    d1=P2-P1; d2=P4-P3
    den=cr(d1,d2)
    t=cr(P3-P1,d2)/torch.where(den.abs()<1e-13,torch.tensor(float('nan'),device=P1.device),den)
    return P1+d1*t.unsqueeze(-1)

def coldev_t(A,B,C):
    return torch.abs(cr(B-A,C-A))/(torch.norm(B-A,dim=-1)+1e-300)

def circum_t(P1,P2,P3):
    M=torch.stack([torch.stack([2*(P2[...,0]-P1[...,0]),2*(P2[...,1]-P1[...,1])],dim=-1),
                   torch.stack([2*(P3[...,0]-P1[...,0]),2*(P3[...,1]-P1[...,1])],dim=-1)],dim=-2)
    rhs=torch.stack([(P2*P2).sum(-1)-(P1*P1).sum(-1),(P3*P3).sum(-1)-(P1*P1).sum(-1)],dim=-1)
    eps=1e-11*torch.eye(2,device=M.device).expand(M.shape[:-2]+(2,2)) if M.dim()>2 else 1e-11*torch.eye(2,device=M.device)
    sol=torch.linalg.solve(M+eps,rhs.unsqueeze(-1)).squeeze(-1)
    bad=torch.isnan(sol).any(-1)|torch.isinf(sol).any(-1)|(torch.norm(sol,dim=-1)>1e8)
    sol=torch.where(bad.unsqueeze(-1),torch.full_like(sol,1e7),sol)
    return sol

def objs_t(pts):
    A,B,C,D=pts[...,0,:],pts[...,1,:],pts[...,2,:],pts[...,3,:]
    d={'A':A,'B':B,'C':C,'D':D}
    d['E']=lineX_t(A,B,C,D)
    d['F']=lineX_t(A,D,B,C)
    d['G']=lineX_t(A,C,B,D)
    d['N1']=(A+C)/2
    d['N2']=(B+D)/2
    for nm,i in [('B1f',1),('D1f',3)]:
        V=pts[...,i,:]
        others=[0,2] if i==1 else [2,0]
        P1,P2=pts[...,others[0],:],pts[...,others[1],:]
        u1=(P1-V)/(torch.norm(P1-V,dim=-1,keepdim=True)+1e-300)
        u2=(P2-V)/(torch.norm(P2-V,dim=-1,keepdim=True)+1e-300)
        d[nm]=lineX_t(V,V+u1+u2,A,C)
    for nm,i,j in [('Tab',0,1),('Tcd',2,3),('Tad',0,3),('Tbc',1,2)]:
        Vi,Vj=pts[...,i,:],pts[...,j,:]
        ti=torch.stack([-Vi[...,1],Vi[...,0]],dim=-1)
        tj=torch.stack([-Vj[...,1],Vj[...,0]],dim=-1)
        d[nm]=lineX_t(Vi,Vi+ti,Vj,Vj+tj)
    E,F,G=d['E'],d['F'],d['G']
    c1=circum_t(E,A,D); r1=torch.norm(E-c1,dim=-1,keepdim=True)
    c2=circum_t(E,B,C); r2=torch.norm(E-c2,dim=-1,keepdim=True)
    dd=c2-c1
    dist=torch.norm(dd,dim=-1,keepdim=True)
    aa=(r1*r1-r2*r2+dist*dist)/(2*dist+1e-300)
    hh=torch.sqrt(torch.clamp(r1*r1-aa*aa,min=0.0))
    xm=c1+aa*dd/(dist+1e-300)
    perp=torch.stack([-dd[...,1],dd[...,0]],dim=-1)/(dist+1e-300)
    cand1=xm+hh*perp
    cand2=xm-hh*perp
    pick=(torch.norm(cand1-E,dim=-1)>torch.norm(cand2-E,dim=-1))
    d['MIQ']=torch.where(pick.unsqueeze(-1),cand1,cand2)
    d['midEF']=(E+F)/2
    d['midGE']=(G+E)/2
    d['midFG']=(F+G)/2
    # 2021G5 tangent-circle centers: through B tangent AC at D1f; through D tangent AC at B1f
    def tangcirc_cent(through,tangpt):
        dd2=C-A
        n=torch.stack([-dd2[...,1],dd2[...,0]],dim=-1)
        n=n/(torch.norm(n,dim=-1,keepdim=True)+1e-300)
        v=tangpt-through
        sv=-(v*v).sum(-1,keepdim=True)/(2*(n*v).sum(-1,keepdim=True)+1e-300)
        return tangpt+n*sv
    d['OBc']=tangcirc_cent(B,d['D1f'])
    d['ODc']=tangcirc_cent(D,d['B1f'])
    return d

def conds_t(pts,d):
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    out={}
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['harm']=la*lc-lb*ld
    out['tang']=la+lc-lb-ld
    def ang(p1,v,p2):
        return torch.atan2(cr(p1-v,p2-v),dt(p1-v,p2-v))
    out['bisA']=ang(B,A,C)-ang(C,A,D)
    out['bisB']=ang(A,B,C)-ang(C,B,D)
    out['ortho']=dt(C-A,D-B)
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
    out['parEFAC']=cr(F-E,C-A)
    out['parEFBD']=cr(F-E,D-B)
    out['parN1N2AB']=cr(d['N2']-d['N1'],B-A)
    for nm in ['Tab','Tcd','Tad','Tbc']:
        out['colT%sG'%nm]=coldev_t(d[nm],G,torch.zeros_like(G))
    out['miqG']=torch.norm(MIQ-G,dim=-1)
    out['miqAC']=coldev_t(MIQ,A,C)
    out['miqEF']=coldev_t(MIQ,E,F)
    # 2021G5 condition: BD1f parallel DB1f
    out['g5par']=cr(d['D1f']-B,d['B1f']-D)/(torch.norm(d['D1f']-B,dim=-1)*torch.norm(d['B1f']-D,dim=-1)+1e-300)
    # tangent intersections collinear with diagonal midpoint
    out['colTabTcdN1']=coldev_t(d['Tab'],d['Tcd'],d['N1'])
    out['colTadTbcN2']=coldev_t(d['Tad'],d['Tbc'],d['N2'])
    # metric constructed-object conditions
    rOB=torch.norm(d['OBc']-d['D1f'],dim=-1)
    rOD=torch.norm(d['ODc']-d['B1f'],dim=-1)
    out['g5eqR']=rOB-rOD
    out['g5centO']=torch.norm(d['OBc'],dim=-1)-torch.norm(d['ODc'],dim=-1)
    out['b1fmid']=torch.norm(d['B1f']-d['N1'],dim=-1)
    out['d1fmid']=torch.norm(d['D1f']-d['N1'],dim=-1)
    out['miqeqEF']=torch.norm(MIQ-E,dim=-1)-torch.norm(MIQ-F,dim=-1)
    out['midefAC']=coldev_t(d['midEF'],A,C)
    out['midefBD']=coldev_t(d['midEF'],B,D)
    # G equidistant vertices (diagonal intersection metric)
    out['geqAC']=torch.norm(G-A,dim=-1)-torch.norm(G-C,dim=-1)
    out['geqBD']=torch.norm(G-B,dim=-1)-torch.norm(G-D,dim=-1)
    return out

def concls_t(pts,d):
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    O=torch.zeros_like(A)
    out={}
    E,F,G,MIQ=d['E'],d['F'],d['G'],d['MIQ']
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
    # concyc tangles with MIQ
    out['cycMIQEG']=cyc4(MIQ,E,G,d['midEF'])
    # 2021G5 conclusion positive control: O on line OBcODc
    out['ctrl_g5']=coldev_t(O,d['OBc'],d['ODc'])
    # new constructions: lines through tangent intersection pairs, perpendicularity
    lenEF=torch.norm(F-E,dim=-1)+1e-300
    lenOG=torch.norm(G-O,dim=-1)+1e-300
    out['perpEFOG']=dt(F-E,G-O)/(lenEF*lenOG)
    # midsegment collinearities
    out['colMidEFGN1']=coldev_t(d['midEF'],d['midGE'],d['N1'])
    out['colMidEFGO']=coldev_t(d['midEF'],d['midGE'],O)
    # tangent intersection pair collinear with G
    out['colTabTcdG']=coldev_t(d['Tab'],d['Tcd'],G)
    out['colTabTcdO']=coldev_t(d['Tab'],d['Tcd'],O)
    out['colTadTbcG']=coldev_t(d['Tad'],d['Tbc'],G)
    out['colTadTbcO']=coldev_t(d['Tad'],d['Tbc'],O)
    # MIQ relations
    out['colMIQGO']=coldev_t(MIQ,G,O)
    # controls
    out['ctrl_newton']=coldev_t(d['N1'],d['N2'],(E+F)/2)
    return out

def solve_batch(ts,cname,niter=60):
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        d=objs_t(pts)
        v=conds_t(pts,d)[cname]
        if (v.abs()<1e-12).all(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2);d2=objs_t(p2)
            v2=conds_t(p2,d2)[cname]
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)
        JJ=(J*J).sum(1)
        act=(JJ>1e-22)&(v.abs()>=1e-12)
        scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
        dts=J*scale.unsqueeze(1)
        dts=torch.clamp(dts,-0.5,0.5)
        for k,i in enumerate([1,2,3]):
            ts[:,i]=ts[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
    pts=mkquad_t(ts)
    d=objs_t(pts)
    final=conds_t(pts,d)[cname].abs()
    return ts,final<1e-10

def measure_uncond(nq=2048,seed=1):
    g=torch.Generator(device='cpu').manual_seed(seed)
    init=torch.rand(nq,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(nq,1),init],dim=1).to(dev)
    pts=mkquad_t(ts);d=objs_t(pts);cc=concls_t(pts,d)
    res={}
    for cn,v in cc.items():
        res[cn]={'frac':(v.abs()<1e-8).float().mean().item(),'med':v.abs().median().item()}
    return res

def scan_gpu(cname,B=512,seed0=0,nbatch=8):
    hits={}
    tot=0
    asym=[]
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0+nb)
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
        if len(ts)<4: continue
        # symmetry collapse measure: gap pattern evenness — kite-ish if alternating gaps equal
        gp=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1)
        kite=(gp[:,0]-gp[:,2]).abs()+(gp[:,1]-gp[:,3]).abs()
        asym.append((kite<0.01).float().mean().item())
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cc=concls_t(pts,d)
        tot+=len(ts)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            frac=(vv<1e-8).float().mean().item()
            hits.setdefault(cn,[]).append(frac)
    return hits,tot,(sum(asym)/len(asym) if asym else 0)

if __name__=='__main__':
    print('dev',dev,flush=True)
    uc=measure_uncond()
    print('UNCOND (frac near-zero / median):',flush=True)
    for cn in sorted(uc): print('  ',cn,'%.3f %.1e'%(uc[cn]['frac'],uc[cn]['med']),flush=True)
    for cname in sys.argv[1:] or ['harm','tang','bisA','ortho','parEFAC','g5par','colTabTcdN1','miqG','miqEF','colTadTbcN2']:
        hits,tot,kite=scan_gpu(cname)
        real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
        ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
        print('cond',cname,'n',tot,'kitefrac %.2f'%kite,'HITS',real,'ctrls-hit',ctrls,flush=True)
