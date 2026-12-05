# GPU conditioned-problem scanner: batched Newton conditioning + conclusion battery
import torch, numpy as np, sys, time
dev='cuda' if torch.cuda.is_available() else 'cpu'
torch.set_default_dtype(torch.float64)

def mkquad_t(ts):
    # ts (...,4) angles -> pts (...,4,2)
    return torch.stack([torch.cos(ts),torch.sin(ts)],dim=-1)

def lineX_t(P1,P2,P3,P4):
    # all (...,2); returns intersection or nan
    d1=P2-P1; d2=P4-P3
    cr=lambda a,b: a[...,0]*b[...,1]-a[...,1]*b[...,0]
    den=cr(d1,d2)
    t=cr(P3-P1,d2)/torch.where(den.abs()<1e-12,torch.tensor(float('nan'),device=P1.device),den)
    return P1+d1*t.unsqueeze(-1)

def coldev_t(A,B,C):
    # distance-ish: cross product normalized
    return torch.abs((B[...,0]-A[...,0])*(C[...,1]-A[...,1])-(B[...,1]-A[...,1])*(C[...,0]-A[...,0]))/(torch.norm(B-A,dim=-1)+1e-300)

def objs_t(pts):
    A,B,C,D=pts[...,0,:],pts[...,1,:],pts[...,2,:],pts[...,3,:]
    d={}
    d['E']=lineX_t(A,B,C,D)
    d['F']=lineX_t(A,D,B,C)
    d['G']=lineX_t(A,C,B,D)
    d['N1']=(A+C)/2
    d['N2']=(B+D)/2
    # bisector feet of B,D on AC
    for nm,i in [('B1f',1),('D1f',3)]:
        V=pts[...,i,:]
        others=[0,2] if i==1 else [2,0]
        P1,P2=pts[...,others[0],:],pts[...,others[1],:]
        u1=(P1-V)/torch.norm(P1-V,dim=-1,keepdim=True)
        u2=(P2-V)/torch.norm(P2-V,dim=-1,keepdim=True)
        d[nm]=lineX_t(V,V+u1+u2,A,C)
    # tangent intersection points
    for nm,i,j in [('Tab',0,1),('Tcd',2,3),('Tad',0,3),('Tbc',1,2)]:
        Vi,Vj=pts[...,i,:],pts[...,j,:]
        ti=torch.stack([-Vi[...,1],Vi[...,0]],dim=-1)
        tj=torch.stack([-Vj[...,1],Vj[...,0]],dim=-1)
        d[nm]=lineX_t(Vi,Vi+ti,Vj,Vj+tj)
    # Miquel point: second intersection of circles EAD and EBC
    E,F,G=d['E'],d['F'],d['G']
    d['midEF']=(E+F)/2
    d['midGE']=(G+E)/2
    d['midFG']=(F+G)/2
    def circum_t(P1,P2,P3):
        M=torch.stack([torch.stack([2*(P2[...,0]-P1[...,0]),2*(P2[...,1]-P1[...,1])],dim=-1),
                       torch.stack([2*(P3[...,0]-P1[...,0]),2*(P3[...,1]-P1[...,1])],dim=-1)],dim=-2)
        rhs=torch.stack([(P2*P2).sum(-1)-(P1*P1).sum(-1),(P3*P3).sum(-1)-(P1*P1).sum(-1)],dim=-1)
        sol=torch.linalg.solve(M,rhs.unsqueeze(-1)).squeeze(-1)
        return sol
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
    # pick the one farther from E (E is the known intersection)
    pick=(torch.norm(cand1-E,dim=-1)>torch.norm(cand2-E,dim=-1))
    d['MIQ']=torch.where(pick.unsqueeze(-1),cand1,cand2)
    d['midEF']=(E+F)/2
    d['midFG']=(F+G)/2
    d['midGE']=(G+E)/2
    return d

def conds_t(pts,d):
    A,B,C,D=pts[...,0,:],pts[...,1,:],pts[...,2,:],pts[...,3,:]
    out={}
    def cr(a,b): return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['harm']=la*lc-lb*ld
    out['tang']=la+lc-lb-ld
    out['sumprod']=la*lc+lb*ld-2*torch.norm(A-C,dim=-1)*torch.norm(B-D,dim=-1)  # ptolemy-ish degenerate?
    def ang(p1,v,p2):
        return torch.atan2(cr(p1-v,p2-v),((p1-v)*(p2-v)).sum(-1))
    out['bisA']=ang(B,A,C)-ang(C,A,D)
    out['bisB']=ang(A,B,C)-ang(C,B,D)
    # perpendicular diagonals
    out['ortho']=((C-A)*(D-B)).sum(-1)
    # EF parallel conditions
    E,F=d['E'],d['F']
    out['parEFAC']=cr(F-E,C-A)
    out['parEFBD']=cr(F-E,D-B)
    # midpoint connector parallel sides
    out['parN1N2AB']=cr(d['N2']-d['N1'],B-A)
    # tangent intersection collinear with G
    G=d['G']
    for nm in ['Tab','Tcd','Tad','Tbc']:
        out['colT%sG'%nm]=coldev_t(d[nm],G,torch.zeros_like(G))
    # Miquel-point conditions
    MIQ=d['MIQ']
    out['miqG']=torch.norm(MIQ-G,dim=-1)
    out['miqAC']=coldev_t(MIQ,A,C)
    out['miqBD']=coldev_t(MIQ,B,D)
    out['miqEF']=coldev_t(MIQ,E,F)
    return out

def concls_t(pts,d):
    A,B,C,D=pts[...,0,:],pts[...,1,:],pts[...,2,:],pts[...,3,:]
    O=torch.zeros_like(A)
    out={}
    E,F,G=d['E'],d['F'],d['G']
    def cr(a,b): return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    # collinearities with O
    for k in ['E','F','Tab','Tcd','Tad','Tbc','B1f','D1f']:
        for k2 in ['N1','N2']:
            out['colO_%s_%s'%(k,k2)]=coldev_t(O,d[k],d[k2])
    # E,G,F pairwise collinear-with
    out['colB1D1O']=coldev_t(d['B1f'],d['D1f'],O)
    # tangent parallel diagonal
    for nm,i in [('tA',0),('tC',2)]:
        V=pts[...,i,:]
        td=torch.stack([-V[...,1],V[...,0]],dim=-1)
        out['par%sBD'%nm]=cr(td,D-B)/(torch.norm(td,dim=-1)*torch.norm(D-B,dim=-1))
        out['par%sAC'%nm]=cr(td,C-A)/(torch.norm(td,dim=-1)*torch.norm(C-A,dim=-1))
    # T points concyc with G and opposite vertices — use coldev proxy via circumcircle dev: compute circumcenter
    def circum_t(P1,P2,P3):
        M=torch.stack([torch.stack([2*(P2[...,0]-P1[...,0]),2*(P2[...,1]-P1[...,1])],dim=-1),
                       torch.stack([2*(P3[...,0]-P1[...,0]),2*(P3[...,1]-P1[...,1])],dim=-1)],dim=-2)
        rhs=torch.stack([(P2*P2).sum(-1)-(P1*P1).sum(-1),(P3*P3).sum(-1)-(P1*P1).sum(-1)],dim=-1)
        try:
            sol=torch.linalg.solve(M,rhs.unsqueeze(-1)).squeeze(-1)
        except Exception:
            sol=torch.full_like(P1,float('nan'))
        return sol
    for nm,i,j in [('Tab',2,3),('Tcd',0,1),('Tad',1,2),('Tbc',0,2)]:
        T=d[nm]
        cc=circum_t(pts[...,i,:],pts[...,j,:],G)
        rad=torch.norm(pts[...,i,:]-cc,dim=-1)
        dev_cyc=torch.abs(torch.norm(T-cc,dim=-1)-rad)/(rad+1e-9)
        out['cyc%sG'%nm]=dev_cyc
    MIQ=d['MIQ']
    # Miquel collinearities/relations
    for k2 in ['G','N1','N2']:
        out['colMIQ%s'%k2]=coldev_t(MIQ,O,d[k2])
    out['miqEqFG']=coldev_t(MIQ,d['midFG'],O)
    # midsegment collinearities
    out['colMidEFGO']=coldev_t(d['midEF'],d['midGE'],O)
    out['colMidEFGN1']=coldev_t(d['midEF'],d['midGE'],d['N1'])
    # perpendicularity EF perp OG normalized
    lenEF=torch.norm(F-E,dim=-1)+1e-300
    lenOG=torch.norm(G-O,dim=-1)+1e-300
    out['perpEFOG']=((F-E)*(G-O)).sum(-1)/(lenEF*lenOG)
    # MIQ lies on circumcircle trivially — dev check as control
    out['ctrl_miqoncirc']=torch.abs(torch.norm(MIQ-O,dim=-1)-1.0)
    # control: newton-gauss (should hit unconditionally)
    out['ctrl_newton']=coldev_t(d['N1'],d['N2'],(E+F)/2)
    return out

def solve_batch(ts,cname,niter=60):
    # ts (B,4): solve condition cname == 0 by moving coords 1,2,3
    mask=torch.ones(ts.shape[0],dtype=torch.bool,device=ts.device)
    ts=ts.clone()
    for it in range(niter):
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cs=conds_t(pts,d)
        v=cs[cname]
        done=v.abs()<1e-12
        mask=mask & ~done
        if not mask.any(): break
        h=1e-6
        J=[]
        for i in [1,2,3]:
            t2=ts.clone();t2[:,i]+=h
            p2=mkquad_t(t2);d2=objs_t(p2)
            v2=conds_t(p2,d2)[cname]
            J.append((v2-v)/h)
        J=torch.stack(J,dim=1)  # (B,3)
        # least norm solution: dt = -v J/(J·J)
        JJ=(J*J).sum(1)
        ok=(JJ>1e-22) & mask
        scale=torch.where(ok,-v/(JJ+1e-300),torch.zeros_like(v))
        dt=J*scale.unsqueeze(1)
        dt=torch.clamp(dt,-0.5,0.5)
        for k,i in enumerate([1,2,3]):
            col=ts[:,i]+torch.where(ok,dt[:,k],torch.zeros_like(v))
            ts[:,i]=col
    pts=mkquad_t(ts)
    d=objs_t(pts)
    final=conds_t(pts,d)[cname].abs()
    converged=final<1e-10
    return ts,converged

def scan_gpu(cname,B=512,seed0=0,nbatch=20):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0+nb)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        # filter min gap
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
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cc=concls_t(pts,d)
        tot+=len(ts)
        for cn,v in cc.items():
            frac=(v.abs()<1e-8).float().mean().item()
            if frac>0.8:
                hits.setdefault(cn,[]).append(frac)
    return hits,tot

if __name__=='__main__':
    print('dev',dev)
    # unconditional baseline first
    g=torch.Generator(device='cpu').manual_seed(1)
    init=torch.rand(512,3,generator=g)*5.5+0.2
    init,_=torch.sort(init,dim=1)
    ts=torch.cat([torch.zeros(512,1),init],dim=1).to(dev)
    pts=mkquad_t(ts);d=objs_t(pts);cc=concls_t(pts,d)
    print('UNCOND frac near-zero per conclusion:')
    for cn,v in sorted(cc.items()):
        print('  ',cn,'%.2f'%(v.abs()<1e-8).float().mean().item())
    for cname in ['harm','tang','bisA','bisB','ortho','parEFAC','parEFBD','colTTabG','miqG','miqAC','miqEF']:
        hits,tot=scan_gpu(cname)
        print('cond',cname,'ntested',tot,'cond-hits:',{k:'%.2f'%np.mean(v) for k,v in hits.items()})
