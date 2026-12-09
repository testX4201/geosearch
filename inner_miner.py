"""Pentagon + interior point miner, inspired by ISL-style hidden-object conditional pentagons.
Labels in logs use F for the interior point P."""
import sys
import numpy as np
import torch
from itertools import combinations
import gpu_miner
from gpu_miner import (lm_solve,unpack,refine_cpu,greedy_diverse,input_keys_and_filters,
                       canonical_angle,canonical_seg,VALL,canon_products,prodkey4,
                       vertex_angle_concyc,vertex_product_relations,isosceles_x_map,
                       object_hit_input_trivial,line_hit_input_trivial,veq_sum_trivial,circumcenter_vertex_coincidences,hit_uses_center_coincidence,sum_difference_collapse,
                       aa_similarity_maps,vprod_similarity_trivial)
from miner3 import convex_hull_order,degenerate,symmetry_axis,scan3_fast,vertex_relations

def inside_convex(P,p,eps=0.01):
    n=5;signs=[]
    for i in range(n):
        a=P[i];b=P[(i+1)%n]
        cr=np.cross(b-a,p-a)
        if abs(cr)<eps:return False
        signs.append(cr>0)
    return all(signs) or not any(signs)

def seeds_inner(batch,rng,device):
    # convex pentagon seeds, then P as a random convex combination of vertices
    z5=gpu_miner.seeds_torch(batch,5,rng,device).detach().cpu().numpy()
    out=[]
    for q in range(batch):
        P5=unpack(z5[q],5)
        w=rng.dirichlet(np.ones(5)*1.5)
        pp=(w[:,None]*P5).sum(0)
        z=np.r_[z5[q],pp]
        out.append(z)
    return torch.tensor(np.array(out),dtype=torch.float64,device=device)

def rand_inner_conds(rng):
    # fixed ISL-2019-style anchoring of P=F, plus nonlinear couplings that may involve F
    base=[('eq','AF','AE'),('eq','BF','BC')]
    V='ABCDEF';segs=[''.join(x) for x in combinations(V,2)]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2):triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples))
    extra=[];tries=0;used=set()
    target=3 if rng.rand()<0.65 else 2
    while len(extra)<target and tries<300:
        tries+=1;t=['ang','ang','ang2','area','areasum','prod','sum','perp'][rng.randint(8)]
        if t in ('eq','perp'):
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2 or (t=='perp' and set(s1)&set(s2)):continue
            key=(t,)+tuple(sorted([s1,s2]))
            if key in used:continue
            used.add(key);extra.append((t,s1,s2))
        elif t=='area':
            tris=list(combinations(V,3))
            tt1=tris[rng.randint(len(tris))];tt2=tris[rng.randint(len(tris))]
            if tt1==tt2 or len(set(tt1)&set(tt2))>=2:continue
            key=(t,)+tuple(sorted([tt1,tt2]))
            if key in used:continue
            used.add(key);extra.append((t,''.join(tt1),''.join(tt2)))
        elif t=='areasum':
            if any(c[0]=='areasum' for c in extra):continue
            tris=list(combinations(V,3))
            ss=list(rng.choice(len(tris),size=4,replace=False));ss=[''.join(tris[int(x)]) for x in ss]
            if len(set(''.join(ss)))<5:continue
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);extra.append(key)
        elif t in ('prod','sum'):
            ss=[str(x) for x in rng.choice(segs,size=4,replace=False)]
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);extra.append((t,)+tuple(ss))
        else:
            t1=triples[rng.randint(len(triples))];t2=triples[rng.randint(len(triples))]
            if t1==t2:continue
            def chord(tt):return ''.join(sorted(tt[0]+tt[2]))
            if chord(t1)==chord(t2):continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in used:continue
            used.add(key);extra.append((t,t1,t2))
    conds=base+extra if len(extra)==target else None
    if extra and not any(any(isinstance(x,str) and 'F' in x for x in c[1:]) for c in extra):return None
    if conds is not None and gpu_miner.angle_fan_decoys(conds,5):return None
    if conds is not None and any(c[0]=='areasum' and gpu_miner.universal_area_relation([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)],6) for c in conds):return None
    return conds

def inner_worker(wid,nfams,seed,batch=512):
    rng=np.random.RandomState(seed+wid*9173);device='cuda' if torch.cuda.is_available() else 'cpu';n=6
    for f in range(nfams):
        conds=rand_inner_conds(rng)
        if conds is None:continue
        tag='inw%d-f%d'%(wid,f)
        if any(gpu_miner.hidden_parallel_areasum(c,n) is not None for c in conds):print(tag,'hidden-parallel-areasum',flush=True);continue
        if any(gpu_miner.affine_rank2_areasum(c,n) for c in conds):print(tag,'affine-rank2-areasum',flush=True);continue
        try:
            z0=seeds_inner(batch,rng,device);z,mx=lm_solve(conds,n,z0)
            zz=z.detach().cpu().numpy();raw=[]
            for q in np.where((mx<2e-7).detach().cpu().numpy())[0]:
                P0=unpack(zz[q],n)
                if not convex_hull_order(P0[:5],5) or degenerate(P0[:5],5):continue
                if not inside_convex(P0[:5],P0[5]):continue
                if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.06:continue
                if np.linalg.norm(P0).max()>80:continue
                raw.append(P0)
                if len(raw)>=60:break
            cands=[]
            for P0 in greedy_diverse(raw,12):
                P=refine_cpu(P0,conds,n)
                if P is not None and convex_hull_order(P[:5],5) and not degenerate(P[:5],5) and inside_convex(P[:5],P[5]):cands.append(P)
            inst=greedy_diverse(cands,8)
        except Exception as ex:
            print(tag,'gpu-error',repr(ex),flush=True);continue
        if len(inst)<8:print(tag,'underdet',len(inst),flush=True);continue
        inputkeys,inputanglekeys,eqclasses,trivialquads=input_keys_and_filters(conds,n,skip_centers={'F'})
        if trivialquads:print(tag,'cyclic-input-trivial',sorted(trivialquads),flush=True);continue
        impeq,augconds=gpu_miner.implied_equalities_metric(conds,n)
        axes=gpu_miner.forced_reflection_axes(augconds,n)
        if axes:print(tag,'forced-reflection-axis',axes,flush=True);continue
        eqtris=gpu_miner.forced_equilateral_triangles(augconds,n)
        if eqtris:print(tag,'forced-equilateral',eqtris,flush=True);continue
        if gpu_miner.equal_side_chain_trivial(augconds,n):print(tag,'equal-side-chain-collapse',flush=True);continue
        if gpu_miner.equichain_product_trivial(augconds,n):print(tag,'equichain-product-collapse',flush=True);continue
        scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(augconds,n,skip_centers={'F'})
        if scantrivialquads:print(tag,'cyclic-input-trivial',sorted(scantrivialquads),flush=True);continue
        vworlds=[vertex_relations(P,n,scaninputkeys,scaneqclasses) for P in inst];vcommon=set.intersection(*vworlds)
        inputprodkeys=canon_products({prodkey4(c[1],c[2],c[3],c[4]) for c in conds if c[0]=='prod'},scaninputkeys)
        inputsumkeys={tuple(sorted(gpu_miner.canon_sum_key((tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))),scaninputkeys))) for c in conds if c[0]=='sum'}
        inputareakeys={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='area'}
        inputprod3keys={gpu_miner.canon_prod3_key((c[1],c[2],c[3]),(c[4],c[5],c[6]),scaninputkeys) for c in conds if c[0]=='prod3'}
        inputptolkeys={gpu_miner.canon_ptol_key((c[1],c[2]),(c[3],c[4]),(c[5],c[6]),scaninputkeys) for c in conds if c[0]=='ptol'}
        inputareasumkeys={gpu_miner.canon_areasum_key((c[1],c[2]),(c[3],c[4])) for c in conds if c[0]=='areasum'}
        aworlds=[vertex_angle_concyc(P,n,scaninputanglekeys,scantrivialquads)|vertex_product_relations(P,n,inputprodkeys,scaninputkeys)|gpu_miner.vertex_area_sum_relations(P,n,inputsumkeys,inputareakeys,scaninputkeys)|gpu_miner.vertex_prod3_relations(P,n,inputprod3keys,scaninputkeys)|gpu_miner.vertex_ptol_relations(P,n,inputptolkeys,scaninputkeys)|gpu_miner.vertex_areasum_relations(P,n,inputareasumkeys) for P in inst]
        acommon=set.intersection(*aworlds)
        oworlds=[scan3_fast(P,n) for P in inst];ocommon=set.intersection(*oworlds)
        xmap=gpu_miner.isosceles_x_map(scaninputanglekeys)
        cmap=circumcenter_vertex_coincidences(eqclasses,n)
        ocommon={h for h in ocommon if not object_hit_input_trivial(h,xmap,scaninputanglekeys) and not line_hit_input_trivial(h,scaninputkeys,scaninputanglekeys,n) and not hit_uses_center_coincidence(h,cmap)}
        vcommon={h for h in vcommon if not gpu_miner.side_angle_collinearity_trivial(augconds,h,n) and not gpu_miner.supplementary_chord_concyc_trivial(augconds,h,n) and not gpu_miner.hidden_parallel_scan_trivial(augconds,h,n) and not veq_sum_trivial(h,augconds,scaneqclasses) and not gpu_miner.multiplicative_trivial(augconds,h,n) and not gpu_miner.additive_area_trivial(augconds,h,n)}
        if sum_difference_collapse(augconds,vcommon,scaneqclasses):print(tag,'sum-difference-collapse',flush=True);continue
        if gpu_miner.structural_simple_collapse(vcommon):print(tag,'structural-simple-collapse',flush=True);continue
        if gpu_miner.angle_cluster_collapse(acommon):print(tag,'angle-cluster-collapse',flush=True);continue
        simaps=aa_similarity_maps(conds,n);acommon={h for h in acommon if not vprod_similarity_trivial(h,simaps) and not gpu_miner.angle_subtraction_trivial(conds,h) and not (h[0]=='vang' and (gpu_miner.input_implies_angle_equality(conds,h[1],h[2]) or gpu_miner.fan_angle_linear_trivial(conds,h[1],h[2],n,skip_centers={'F'}))) and not gpu_miner.ang2_bisector_trivial(conds,h) and not gpu_miner.area_product_angle_trivial(conds,h) and not gpu_miner.area_angle_product_trivial(augconds,h,n) and not (h[0]=='varea' and gpu_miner.input_implies_area_equality(conds,h[1],h[2])) and not gpu_miner.multiplicative_trivial(augconds,h,n) and not gpu_miner.supplementary_chord_concyc_trivial(augconds,h,n) and not gpu_miner.hidden_parallel_scan_trivial(augconds,h,n) and not gpu_miner.additive_area_trivial(augconds,h,n)}
        ocommon={h for h in ocommon if not gpu_miner.concyc_trivial_by_angle_closure(h,acommon,scaninputanglekeys,augconds)}
        # require at least one reported hit involving the interior point F, otherwise P is decorative here
        def usesF(h):return 'F' in str(h)
        vcommon={h for h in vcommon if usesF(h)};acommon={h for h in acommon if usesF(h)};ocommon={h for h in ocommon if usesF(h)}
        ocommon={h for h in ocommon if not gpu_miner.linecoin_bisector_input(h,conds) and not gpu_miner.circumcenter_pencil_trivial(augconds,h,n) and not gpu_miner.circumcenter_chord_collinearity_trivial(h)}
        if len(ocommon)>100:print(tag,'object-explosion',len(ocommon),flush=True);continue
        if vcommon or acommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'AHITS',len(acommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:10]:print('  VHIT',tag,c,flush=True)
            for c in sorted(acommon)[:10]:print('  AHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:10]:print('  OHIT',tag,c,flush=True)
        else:print(tag,'barren',flush=True)
if __name__=='__main__':inner_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 512)
