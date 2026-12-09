"""Miner for bicentric pentagons/hexagons: polygons simultaneously cyclic and tangential.
The bicentric constraints are built into the family; random extra nonlinear couplings are layered on top."""
import sys
import numpy as np
import torch
from scipy.optimize import least_squares
from tangent_miner import tpoints_torch,seeds_tangent,tpoints_np
import gpu_miner
from gpu_miner import (VALL,greedy_diverse,input_keys_and_filters,canon_products,prodkey4,
                       vertex_angle_concyc,vertex_product_relations,isosceles_x_map,
                       object_hit_input_trivial,line_hit_input_trivial,veq_sum_trivial,circumcenter_vertex_coincidences,hit_uses_center_coincidence,sum_difference_collapse,
                       aa_similarity_maps,vprod_similarity_trivial)
from miner3 import convex_hull_order,degenerate,symmetry_axis,scan3_fast,vertex_relations
from universal_controls import tangential_universal,cyclic_universal

def circum_torch(P):
    a,b,c=P[0],P[1],P[2]
    A=torch.stack([2*(b-a),2*(c-a)])
    rhs=torch.stack([(b*b).sum()-(a*a).sum(),(c*c).sum()-(a*a).sum()])
    cc=torch.linalg.solve(A,rhs)
    r2=((cc-a)*(cc-a)).sum()
    return torch.stack([((cc-P[i])*(cc-P[i])).sum()-r2 for i in range(3,P.shape[0])])

def circum_np(P):
    a,b,c=P[0],P[1],P[2]
    A=np.array([2*(b-a),2*(c-a)])
    rhs=np.array([b@b-a@a,c@c-a@a])
    cc=np.linalg.solve(A,rhs);r2=(cc-a)@(cc-a)
    return np.array([(cc-P[i])@(cc-P[i])-r2 for i in range(3,len(P))])

def make_bresid_torch(conds,n):
    def resid(z):
        P=tpoints_torch(z,n)
        V=VALL[:n]
        def sv(s):return P[V.index(s[0])]-P[V.index(s[1])]
        def acosang(t):
            b=V.index(t[1]);v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        rs=list(circum_torch(P))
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
            elif c[0] in ('prod','sum'):
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                if c[0]=='prod':rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
                else:rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
        return torch.stack(rs)
    return resid

def lm_bsolve(conds,n,z0,iters=28):
    batch,nvar=z0.shape;fres=make_bresid_torch(conds,n)
    z=z0.detach().clone();lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None]
    jacsingle=torch.func.jacrev(fres)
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

def cpu_bresid_z(z,conds,n):
    P=tpoints_np(z,n)
    if P is None:return np.ones((n-3)+len(conds))*100
    return np.r_[circum_np(P),gpu_miner.cpu_resid(P,conds)]

def refine_bicentric(z0,conds,n):
    try:
        sol=least_squares(lambda z:cpu_bresid_z(z,conds,n),z0,method='trf',max_nfev=500,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        P=tpoints_np(sol.x,n)
        if P is not None and np.abs(cpu_bresid_z(sol.x,conds,n)).max()<1e-10:return P
    except Exception:pass
    return None

def bicentric_worker(wid,n,nfams,k,seed,batch=384):
    rng=np.random.RandomState(seed+wid*11939);device='cuda' if torch.cuda.is_available() else 'cpu'
    for f in range(nfams):
        conds=gpu_miner.rand_gpu_conds(rng,n,k)
        if conds is None:continue
        # parallelism in a bicentric polygon usually collapses to symmetry/arc triviality
        if any(c[0] in ('para','ang') for c in conds):continue
        tag='bw%d-f%d-n%d'%(wid,f,n)
        try:
            z0=seeds_tangent(batch,n,rng,device);z,mx=lm_bsolve(conds,n,z0)
            good=(mx<3e-7).detach().cpu().numpy();zz=z.detach().cpu().numpy();raw=[];qz=[]
            for q in np.where(good)[0]:
                P0=tpoints_np(zz[q],n)
                if P0 is None or not np.isfinite(P0).all():continue
                if not convex_hull_order(P0,n) or degenerate(P0,n):continue
                if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08:continue
                if np.linalg.norm(P0).max()>80:continue
                raw.append(P0);qz.append(zz[q])
                if len(raw)>=60:break
            cands=[]
            for P0,zq in zip(raw,qz):
                P=refine_bicentric(zq,conds,n)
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
        # cyclic base makes all vertex-angle chord equalities and vertex concyclicities tautological
        acommon={h for h in acommon if h[0]=='vprod'}
        oworlds=[scan3_fast(P,n) for P in inst];ocommon=set.intersection(*oworlds)
        xmap=isosceles_x_map(inputanglekeys)
        cmap=circumcenter_vertex_coincidences(eqclasses,n)
        ocommon={h for h in ocommon if not object_hit_input_trivial(h,xmap,inputanglekeys) and not line_hit_input_trivial(h,inputkeys,inputanglekeys,n) and not hit_uses_center_coincidence(h,cmap)}
        ocommon={h for h in ocommon if not tangential_universal(h,n)[0] and not cyclic_universal(h,n)[0]}
        vcommon={h for h in vcommon if not veq_sum_trivial(h,conds,eqclasses)}
        if sum_difference_collapse(conds,vcommon,eqclasses):print(tag,'sum-difference-collapse',flush=True);continue
        simaps=aa_similarity_maps(conds,n);acommon={h for h in acommon if not vprod_similarity_trivial(h,simaps)}
        if vcommon or acommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'AHITS',len(acommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:10]:print('  VHIT',tag,c,flush=True)
            for c in sorted(acommon)[:10]:print('  AHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:10]:print('  OHIT',tag,c,flush=True)
        else:print(tag,'barren',flush=True)
if __name__=='__main__':bicentric_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
