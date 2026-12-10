"""GPU miner for cyclic pentagons/hexagons with coupled nonlinear metric/circular conditions."""
import sys
import numpy as np
import torch
from scipy.optimize import least_squares
import gpu_miner
from gpu_miner import (VALL,greedy_diverse,input_keys_and_filters,canon_products,prodkey4,
                       vertex_angle_concyc,vertex_product_relations,isosceles_x_map,
                       object_hit_input_trivial,line_hit_input_trivial,veq_sum_trivial,
                       aa_similarity_maps,vprod_similarity_trivial,circumcenter_vertex_coincidences,
                       hit_uses_center_coincidence,sum_difference_collapse)
from miner3 import convex_hull_order,degenerate,symmetry_axis,scan3_fast,vertex_relations
from universal_controls import cyclic_universal

def cpoints_torch(z,n):
    zero=z.sum()*0.0
    logits=torch.cat([z.new_zeros(1),z])
    weights=torch.softmax(logits,dim=0)
    gaps=weights*(2*np.pi)
    cum=torch.cumsum(gaps,dim=0)
    th=torch.cat([z.new_zeros(1),cum[:-1]])
    return torch.stack([torch.stack([torch.cos(t),torch.sin(t)]) for t in th])

def cpoints_np(z,n):
    logits=np.r_[0.0,z];weights=np.exp(logits-logits.max());weights=weights/weights.sum()
    gaps=weights*(2*np.pi);th=np.r_[0.0,np.cumsum(gaps)[:-1]]
    return np.c_[np.cos(th),np.sin(th)]

def make_cresid_torch(conds,n):
    def resid(z):
        P=cpoints_torch(z,n);V=VALL[:n]
        def sv(s):return P[V.index(s[0])]-P[V.index(s[1])]
        def acosang(t):
            b=V.index(t[1]);v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        rs=[]
        for c in conds:
            if c[0]=='eq':rs.append((sv(c[1])*sv(c[1])).sum()-(sv(c[2])*sv(c[2])).sum())
            elif c[0]=='para':
                v1=sv(c[1]);v2=sv(c[2]);rs.append(v1[0]*v2[1]-v1[1]*v2[0])
            elif c[0]=='perp':rs.append((sv(c[1])*sv(c[2])).sum())
            elif c[0]=='area':
                def ar(t):
                    a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
            elif c[0]=='ang':rs.append(acosang(c[1])-acosang(c[2]))
            elif c[0]=='ang2':rs.append(torch.sqrt((1+acosang(c[1]))/2+1e-30)-acosang(c[2]))
            elif c[0] in ('prod','sum','prod3','ptol'):
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                if c[0]=='prod':rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
                elif c[0]=='sum':rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
                elif c[0]=='prod3':rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
                else:rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
        return torch.stack(rs)
    return resid

def lm_csolve(conds,n,z0,iters=24):
    batch,nvar=z0.shape;fres=make_cresid_torch(conds,n)
    z=z0.detach().clone();lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None];jacsingle=torch.func.jacrev(fres)
    for _ in range(iters):
        R=torch.vmap(fres)(z);loss=(R*R).sum(1);J=torch.vmap(jacsingle)(z)
        JTJ=torch.einsum('bki,bkj->bij',J,J)+lam[:,None,None]*eye
        rhs=torch.einsum('bki,bk->bi',J,R)
        try:delta=torch.linalg.solve(JTJ,rhs)
        except Exception:delta=torch.linalg.lstsq(JTJ,rhs[:,:,None]).solution[:,:,0]
        zn=z-delta;Rn=torch.vmap(fres)(zn);ln=(Rn*Rn).sum(1)
        acc=(ln<loss)&torch.isfinite(ln)
        z=torch.where(acc[:,None],zn,z);lam=torch.where(acc,lam*0.35,lam*12).clamp(1e-11,1e8)
    R=torch.vmap(fres)(z)
    return z,torch.abs(R).max(1).values

def seeds_cyclic(batch,n,rng,device):
    return torch.tensor(np.array([rng.normal(0,.5,n-1) for _ in range(batch)]),dtype=torch.float64,device=device)

def cpu_cresid_z(z,conds,n):return gpu_miner.cpu_resid(cpoints_np(z,n),conds)
def refine_cyclic(z0,conds,n):
    try:
        sol=least_squares(lambda z:cpu_cresid_z(z,conds,n),z0,method='trf',max_nfev=400,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        if np.abs(cpu_cresid_z(sol.x,conds,n)).max()<1e-10:return cpoints_np(sol.x,n)
    except Exception:pass
    return None

def cyclic_worker(wid,n,nfams,k,seed,batch=512):
    rng=np.random.RandomState(seed+wid*13131);device='cuda' if torch.cuda.is_available() else 'cpu'
    for f in range(nfams):
        conds=gpu_miner.rand_gpu_conds(rng,n,k)
        if conds is None:continue
        # in a cyclic polygon, plain angle equalities are single-chord curvilinear linearizations
        if any(c[0] in ('ang','para') for c in conds):continue
        tag='cw%d-f%d-n%d'%(wid,f,n)
        try:
            z0=seeds_cyclic(batch,n,rng,device);z,mx=lm_csolve(conds,n,z0)
            good=(mx<2e-7).detach().cpu().numpy();zz=z.detach().cpu().numpy();raw=[];qz=[]
            for q in np.where(good)[0]:
                P0=cpoints_np(zz[q],n)
                if not convex_hull_order(P0,n) or degenerate(P0,n):continue
                if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08:continue
                raw.append(P0);qz.append(zz[q])
                if len(raw)>=60:break
            cands=[]
            for P0,zq in zip(raw,qz):
                P=refine_cyclic(zq,conds,n)
                if P is not None and convex_hull_order(P,n) and not degenerate(P,n):cands.append(P)
                if len(greedy_diverse(cands,8))>=8 and len(cands)>12:break
            inst=greedy_diverse(cands,8)
        except Exception as ex:
            print(tag,'gpu-error',repr(ex),flush=True);continue
        if len(inst)<8:print(tag,'underdet',len(inst),flush=True);continue
        symct=sum(1 for P in inst if symmetry_axis(P,n))
        if symct>=len(inst)-1:print(tag,'symmetric-degenerate',flush=True);continue
        inputkeys,inputanglekeys,eqclasses,trivialquads=input_keys_and_filters(conds,n)
        vworlds=[vertex_relations(P,n,inputkeys,eqclasses) for P in inst];vcommon=set.intersection(*vworlds)
        inputprodkeys=canon_products({prodkey4(c[1],c[2],c[3],c[4]) for c in conds if c[0]=='prod'},inputkeys)
        aworlds=[vertex_angle_concyc(P,n,inputanglekeys,trivialquads)|vertex_product_relations(P,n,inputprodkeys,inputkeys) for P in inst]
        acommon=set.intersection(*aworlds)
        # cyclic base makes vertex angle equalities/concyclicities tautological chord restatements
        acommon={h for h in acommon if h[0]=='vprod'}
        oworlds=[scan3_fast(P,n) for P in inst];ocommon=set.intersection(*oworlds)
        # in a cyclic polygon every subtriangle circumcenter is the same O; retain only OABC as representative
        ocommon={h for h in ocommon if not any(('O'+x) in str(h) for x in ['ABD','ABE','ABF','ACD','ACE','ACF','ADE','ADF','AEF','BCD','BCE','BCF','BDE','BDF','BEF','CDE','CDF','CEF','DEF'])}
        xmap=isosceles_x_map(inputanglekeys);cmap=circumcenter_vertex_coincidences(eqclasses,n)
        ocommon={h for h in ocommon if not object_hit_input_trivial(h,xmap,inputanglekeys) and not line_hit_input_trivial(h,inputkeys,inputanglekeys,n) and not hit_uses_center_coincidence(h,cmap)}
        ocommon={h for h in ocommon if not cyclic_universal(h,n)[0]}
        vcommon={h for h in vcommon if not veq_sum_trivial(h,conds,eqclasses)}
        if sum_difference_collapse(conds,vcommon,eqclasses):print(tag,'sum-difference-collapse',flush=True);continue
        simaps=aa_similarity_maps(conds,n);acommon={h for h in acommon if not vprod_similarity_trivial(h,simaps)}
        if vcommon or acommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'AHITS',len(acommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:10]:print('  VHIT',tag,c,flush=True)
            for c in sorted(acommon)[:10]:print('  AHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:10]:print('  OHIT',tag,c,flush=True)
        else:print(tag,'barren',flush=True)
if __name__=='__main__':cyclic_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
