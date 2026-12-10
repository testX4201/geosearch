"""Backward-invention scan for fully cyclic hexagons with coupled nonlinear metric constraints.
Choose two random metric base conditions plus a metric target, solve the backward locus,
scan exact simple metric consequences, then forward-validate base+input => target."""
import sys,time,pickle,itertools
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import gpu_miner
from gpu_miner import VALL,greedy_diverse
from cyclic_miner import lm_csolve,seeds_cyclic,cpoints_np,refine_cyclic
from miner3 import convex_hull_order,degenerate
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(1291+wid)
V=VALL[:6]
segs=[''.join(x) for x in itertools.combinations(V,2)]
tris=[''.join(x) for x in itertools.combinations(V,3)]
allquads={''.join(x) for x in itertools.combinations(V,4)}
idx={v:i for i,v in enumerate(V)}

def clean_pair_sides(ss):
    return not (set(ss[0])&set(ss[1]))

def support_metric(t):
    if t[0] in ('prod','sum'):return set(''.join(t[1:]))
    if t[0] in ('prod3','ptol'):return set(''.join(t[1:]))
    if t[0]=='area':return set(t[1]+t[2])
    if t[0]=='areasum':return set(''.join(t[1:]))
    return set()

def rand_metric(rng,allow_area=True):
    for _ in range(200):
        u=rng.rand()
        if u<0.34:
            ss=list(map(str,rng.permutation(segs)[:4]))
            if len(set(ss))<4:continue
            t=('prod',ss[0],ss[1],ss[2],ss[3])
            if set(ss[:2])&set(ss[2:]):continue
            if len(support_metric(t))>=5:return t
        elif u<0.58:
            ss=list(map(str,rng.permutation(segs)[:4]))
            t=('sum',ss[0],ss[1],ss[2],ss[3])
            if set(ss[:2])&set(ss[2:]):continue
            if len(support_metric(t))>=5:return t
        elif u<0.73:
            ss=list(map(str,rng.permutation(segs)[:6]))
            if len(set(ss))<6:continue
            t=('ptol',)+tuple(ss)
            if len(support_metric(t))==6:return t
        elif u<0.86:
            ss=list(map(str,rng.permutation(segs)[:6]))
            if len(set(ss))<6:continue
            t=('prod3',)+tuple(ss)
            if len(support_metric(t))==6:return t
        elif allow_area and u<0.95:
            tt=list(map(str,rng.permutation(tris)[:2]))
            if len(set(tt[0])&set(tt[1]))>=2:continue
            t=('area',tt[0],tt[1])
            if len(support_metric(t))>=5:return t
        elif allow_area:
            continue
    return None

def canon_input(c):
    return gpu_miner.canonical_cond_signature(c)

def eqsig(c):
    """Canonical equality-of-two-expressions signature; swapping the two sides is identical."""
    if c[0] in ('sum','prod'):
        a=tuple(sorted([c[1],c[2]]));b=tuple(sorted([c[3],c[4]]))
        return (c[0],tuple(sorted([a,b])))
    if c[0]=='prod3':
        a=tuple(sorted(c[1:4]));b=tuple(sorted(c[4:7]))
        return (c[0],tuple(sorted([a,b])))
    if c[0]=='area':return ('area',tuple(sorted([c[1],c[2]])))
    return canon_input(c)

def as_input(h):
    if h[0]=='vprod':return ('prod',h[1][0],h[1][1],h[2][0],h[2][1])
    if h[0]=='vsum':return ('sum',h[1][0],h[1][1],h[2][0],h[2][1])
    if h[0]=='vptol':return ('ptol',h[1][0],h[1][1],h[2][0],h[2][1],h[3][0],h[3][1])
    if h[0]=='vprod3':return ('prod3',h[1][0],h[1][1],h[1][2],h[2][0],h[2][1],h[2][2])
    # chord-equality and perpendicularity inputs are linear/arc-equality encodings on a fixed circumcircle
    if h[0] in ('veq','vperp','vpara'):return None
    if h[0]=='varea':return ('area',h[1],h[2])
    if h[0]=='vareasum':return ('areasum',h[1],h[2],h[3],h[4])
    return None

def as_hit(t):
    if t[0]=='prod':return ('vprod',(t[1],t[2]),(t[3],t[4]))
    if t[0]=='sum':return ('vsum',(t[1],t[2]),(t[3],t[4]))
    if t[0]=='ptol':return ('vptol',(t[1],t[2]),(t[3],t[4]),(t[5],t[6]))
    if t[0]=='prod3':return ('vprod3',(t[1],t[2],t[3]),(t[4],t[5],t[6]))
    if t[0]=='area':return ('varea',t[1],t[2])
    if t[0]=='areasum':return ('vareasum',(t[1],t[2]),(t[3],t[4]))
    return (t[0],)+tuple(t[1:])

def eval_target(P,t):
    return float(target_res(P,as_hit(t)))

def solve_cycmetric(conds,n=6,seed=0,batch=768,need=6):
    import torch
    device='cuda' if torch.cuda.is_available() else 'cpu'
    z0=seeds_cyclic(batch,n,rng,device)
    z,mx=lm_csolve(conds,n,z0)
    good=(mx<2e-7).detach().cpu().numpy();zz=z.detach().cpu().numpy()
    qs=np.where(good)[0]
    if len(qs)<need:return []
    zsel=greedy_diverse([zz[q] for q in qs],min(len(qs),need*4))
    raw=[]
    for zq in zsel:
        P=refine_cyclic(zq,conds,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):raw.append(P)
    def collscore(P):
        ls=[np.linalg.norm(P[i]-P[j]) for i,j in itertools.combinations(range(n),2)]
        return min(abs(ls[i]-ls[j])/max(1e-9,ls[i],ls[j]) for i,j in itertools.combinations(range(len(ls)),2))
    raw=sorted(raw,key=collscore,reverse=True)
    out=[]
    for P in raw:
        if not out or min(np.linalg.norm(P.flatten()-Q.flatten()) for Q in out)>0.08:out.append(P)
        if len(out)>=need:break
    return out

def scan_world(inst):
    vv=[]
    for P in inst:
        w=set()
        w|=gpu_miner.vertex_relations(P,6,set(),set())
        w|=gpu_miner.vertex_product_relations(P,6,set(),set())
        w|=gpu_miner.vertex_ptol_relations(P,6,set(),set())
        w|=gpu_miner.vertex_area_sum_relations(P,6,set(),set(),set())
        vv.append(w)
    return set.intersection(*vv)

def numerical_symmetry_branch(fs,n=6):
    if len(fs)<2:return False
    segs2=list(itertools.combinations(V,2))
    for mp in gpu_miner.dihedral_permutations(n):
        if all(mp[v]==v for v in mp):continue
        worst=0.0
        for P in fs:
            for a,b in segs2:
                aa,bb=mp[a],mp[b]
                x=float(np.linalg.norm(P[idx[a]]-P[idx[b]]));y=float(np.linalg.norm(P[idx[aa]]-P[idx[bb]]))
                worst=max(worst,abs(x-y)/max(1e-9,x,y))
        if worst<1e-7:return True
    return False

def cyclic_scan_conditions(extra):
    out=[]
    for q in sorted(allquads):
        out.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
    return out+list(extra)

print('bwcm start',wid,flush=True)
out=[];seen=set()
for step in range(100000):
    base=[]
    for tr in range(200):
        b1=rand_metric(rng);b2=rand_metric(rng)
        if b1 is None or b2 is None or eqsig(b1)==eqsig(b2):continue
        if len(support_metric(b1)|support_metric(b2))<6:continue
        base=[b1,b2];break
    t=rand_metric(rng)
    if not base or t is None:continue
    if eqsig(t) in {eqsig(x) for x in base}:continue
    # skip targets that are immediate one-monomial rearrangements of universal cyclic Ptolemy
    if gpu_miner.cyclic_ptol_repackaging(t,allquads,6):continue
    if gpu_miner.sas_product_in_cyclic_quads(t,allquads,6):continue
    key=(tuple(map(str,base)),tuple(map(str,t)))
    if key in seen:continue
    seen.add(key)
    try:inst=solve_cycmetric(base+[t],6,seed=3000+29*step+wid,batch=768,need=6)
    except Exception:continue
    if len(inst)<6:continue
    if numerical_symmetry_branch(inst,6):
        print('bwcm',wid,step,base,t,'symbase',flush=True);continue
    try:common=scan_world(inst)
    except Exception:continue
    scanconds=cyclic_scan_conditions(base+[t])
    goods=[]
    for h in sorted(common,key=repr):
        if h==as_hit(t):continue
        ci=as_input(h)
        if ci is None or ci[0]=='para':continue
        if eqsig(ci) in {eqsig(x) for x in base} or eqsig(ci)==eqsig(t):continue
        if gpu_miner.cyclic_ptol_repackaging(ci,allquads,6):continue
        if gpu_miner.sas_product_in_cyclic_quads(ci,allquads,6):continue
        if (gpu_miner.additive_product_linear_trivial(scanconds,h,6) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,6) or gpu_miner.lengthsum_linear_trivial(scanconds,h)
         or gpu_miner.multiplicative_trivial(scanconds,h,6) or gpu_miner.additive_product_trivial(scanconds,h,set())
         or gpu_miner.additive_sum_trivial(scanconds,h,set()) or gpu_miner.additive_area_trivial(scanconds,h,6)
         or gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,6)):continue
        if gpu_miner.reflection_symmetry_dimension_trap(base+[ci],h,6):continue
        used=set()
        for x in base+[ci]:used|=support_metric(x)
        if len(used)<6:continue
        goods.append((h,ci))
    if not goods:
        print('bwcm',wid,step,base,t,'solutions',len(inst),'barren',flush=True);continue
    print('bwcm',wid,step,base,t,'solutions',len(inst),'rawhits',len(goods),flush=True)
    tried=set();singlesuccess=set()
    def validate(fwd,desc):
        th=as_hit(t)
        if gpu_miner.sas_product_in_cyclic_quads(t,allquads,6):return False
        if gpu_miner.reflection_symmetry_dimension_trap(fwd,th,6):return False
        if gpu_miner.lengthsum_linear_trivial(list(fwd),th):return False
        _alg=cyclic_scan_conditions(fwd)
        if (gpu_miner.multiplicative_trivial(_alg,th,6) or gpu_miner.additive_product_trivial(_alg,th,set())
         or gpu_miner.additive_sum_trivial(_alg,th,set()) or gpu_miner.additive_area_trivial(_alg,th,6)):return False
        key=tuple(map(str,fwd))
        if key in tried:return False
        tried.add(key)
        try:fs=solve_cycmetric(fwd,6,seed=7100+step,batch=768,need=5)
        except Exception:return False
        if len(fs)<5:return False
        res=[eval_target(P,t) for P in fs]
        if max(map(abs,res))>=2e-7:
            print('  cmreject',desc,'res',round(max(map(abs,res)),4),flush=True);return False
        if numerical_symmetry_branch(fs,6):
            print('  cmsymbranch',desc,'target',t,flush=True);return False
        # input should not merely be proportional to target on the base manifold
        try:
            amb=solve_cycmetric(fwd[:-1],6,seed=9900+step,batch=640,need=5)
            if len(amb)>=4 and gpu_miner.ambient_ratio_repackaging(amb,fwd[-1],th):
                print('  cmambientrepackage',desc,'target',t,flush=True);return False
        except Exception:pass
        relaxinfo=[];decoy=False
        for kk in range(len(fwd)):
            sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
            for sd in range(2):
                try:zz=solve_cycmetric(sub,6,seed=9200+37*sd+step,batch=512,need=2)
                except Exception:continue
                vals += [eval_target(P,t) for P in zz]
            relaxinfo.append((kk,vals))
            if vals and max(map(abs,vals))<2e-7:decoy=True;break
        if decoy:
            print('  cmdecoy',desc,'target',t,'hyp',kk,flush=True);return False
        rec={'base':base,'input':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd}
        out.append(rec);pickle.dump(out,open('bwcm%d_hits.pkl'%wid,'wb'))
        print('  BWCM-CAND',desc,'target',t,'res',max(map(abs,res)),'n',len(fs),flush=True)
        return True
    for h,ci in goods[:4]:
        if validate(base+[ci],ci):singlesuccess.add(eqsig(ci))
    for (h1,c1),(h2,c2) in itertools.combinations(goods[:5],2):
        if eqsig(c1) in singlesuccess or eqsig(c2) in singlesuccess:continue
        validate(base+[c1,c2],('pair',c1,c2))
