"""Backward-invention scan for tangential octagons with two distinct overlapping circumcircles.
Impose a nonlinear target, scan simple exact metric/angle relations on the backward locus,
then forward-validate the reversed implication."""
import sys,time,pickle,os
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import lanevalidate,gpu_miner
from gpu_miner import VALL
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(917+wid)
# expand vertex alphabet for octagon lanes
import gpu_miner as _gm
try:
 import mixed_miner as _mm; _mm.VALL='ABCDEFGH'
except Exception: pass
_gm.VALL='ABCDEFGH'
VALL='ABCDEFGH'
V=VALL[:8]
# distinct-circle quadruple pairs: intersection exactly 2, union all 6
pairs=[]
for q1 in __import__('itertools').combinations(range(8),4):
 for q2 in __import__('itertools').combinations(range(8),4):
  if q1>=q2:continue
  if len(set(q1)&set(q2))==0 and len(set(q1)|set(q2))==8:
   aa=''.join(V[i] for i in q1);bb=''.join(V[i] for i in q2)
   if aa in {'ABDE','ACDF','BCEF'} or bb in {'ABDE','ACDF','BCEF'}:continue
   pairs.append((aa,bb))
# target catalog: angle, product, and Ptolemy couplings using all/most vertices
segs=[''.join(x) for x in __import__('itertools').combinations(V,2)]
angs=[gpu_miner.canonical_angle(''.join(x)) for x in __import__('itertools').permutations(V,3)]
angs=sorted(set(a for a in angs if len(set(a))==3))
targets=[]
# sampled broad catalog for the much larger octagon grammar
while len([x for x in targets if x[0]=='ang'])<450:
 a,b=[angs[int(i)] for i in rng.randint(0,len(angs),2)]
 if a!=b and len(set(a+b))>=5:targets.append(('ang',a,b))
pairkeys=[tuple(sorted(x)) for x in __import__('itertools').combinations(segs,2)]
while len([x for x in targets if x[0]=='prod'])<1000:
 p1,p2=[pairkeys[int(x)] for x in rng.choice(len(pairkeys),size=2,replace=False)]
 if len(set(''.join(p1+p2)))>=5 and not set(p1)&set(p2):targets.append(('prod',p1[0],p1[1],p2[0],p2[1]))
def sample_unique(items,k,make):
 st=set();tries=0
 while len(st)<k and tries<30*k:
  tries+=1;z=make();st.add(z)
 targets.extend(sorted(st))
tris=[''.join(x) for x in __import__('itertools').combinations(V,3)]
while len([x for x in targets if x[0]=='sum'])<700:
 a,b,c,d=[segs[int(i)] for i in rng.randint(0,len(segs),4)]
 if len(set(a+b+c+d))>=5:targets.append(('sum',a,b,c,d))
while len([x for x in targets if x[0]=='ptol'])<900:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))>=6:targets.append(('ptol',)+tuple(ss))
while len([x for x in targets if x[0]=='prod3'])<700:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))>=6:targets.append(('prod3',)+tuple(ss))
for t1,t2 in __import__('itertools').combinations(tris,2):
 if len(set(t1+t2))>=5:targets.append(('area',t1,t2))
print('bwoct start',wid,'pairs',len(pairs),'targets',len(targets),flush=True)
out=[]
seen=set()

def eval_target(P,t):
 if t[0]=='ang':return float(target_res(P,('vang',t[1],t[2])))
 if t[0]=='prod':return float(target_res(P,('vprod',(t[1],t[2]),(t[3],t[4]))))
 if t[0]=='sum':return float(target_res(P,('vsum',(t[1],t[2]),(t[3],t[4]))))
 if t[0]=='ptol':return float(target_res(P,('vptol',(t[1],t[2]),(t[3],t[4]),(t[5],t[6]))))
 if t[0]=='prod3':return float(target_res(P,('vprod3',(t[1],t[2],t[3]),(t[4],t[5],t[6]))))
 if t[0]=='perp':return float(target_res(P,('vperp',t[1],t[2])))
 if t[0]=='area':return float(target_res(P,('varea',t[1],t[2])))
 return float(target_res(P,t))


def two_center_fan_trivial(scanconds,h):
    """Heuristic backward-lane kill: simultaneous endpoint replacement in an input
    angle equality whose two increment angles are themselves cyclicity-derived equal."""
    if h[0]!='vang':return False
    derived={tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'}
    def eps(a):return {a[0],a[2]}
    for c in scanconds:
        if c[0]!='ang':continue
        for a,b,x,y in [(c[1],c[2],h[1],h[2]),(c[1],c[2],h[2],h[1]),(c[2],c[1],h[1],h[2]),(c[2],c[1],h[2],h[1])]:
            if len(a)!=3 or len(b)!=3 or len(x)!=3 or len(y)!=3:continue
            if a[1]!=x[1] or b[1]!=y[1]:continue
            sh1=eps(a)&eps(x);sh2=eps(b)&eps(y)
            if len(sh1)!=1 or len(sh2)!=1:continue
            n1=list(eps(a)^eps(x));n2=list(eps(b)^eps(y))
            if len(n1)!=2 or len(n2)!=2:continue
            i1=gpu_miner.canonical_angle(n1[0]+a[1]+n1[1])
            i2=gpu_miner.canonical_angle(n2[0]+b[1]+n2[1])
            if tuple(sorted([i1,i2])) in derived:return True
    return False

def zigzag_inferences(conds,basequads,n=6):
    """Vertex-angle equalities forced by the incenter perpendicular-bisector mechanism."""
    keys={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='ang'}
    supp=set()
    for q in basequads:
        for ak in gpu_miner.cyc_quad_anglekeys_gpu(q):keys.add(tuple(sorted(ak)))
        supp |= gpu_miner.cyc_quad_suppkeys_gpu(q)
    af,_=gpu_miner.angle_eq_supp_closure(keys,supp)
    return gpu_miner.zigzag_incenter_vertex_equalities(af,n)|gpu_miner.tangential_equal_adjacent_side_vertex_angles(conds,n)

def scan_world(inst,n):
 vv=[gpu_miner.vertex_angle_concyc(P,n,set(),set())|gpu_miner.vertex_relations(P,n,set(),set())|gpu_miner.vertex_product_relations(P,n,set(),set())|gpu_miner.vertex_prod3_relations(P,n,set(),set())|gpu_miner.vertex_ptol_relations(P,n,set(),set())|gpu_miner.vertex_area_sum_relations(P,n,set(),set(),set()) for P in inst]
 return set.intersection(*vv)
def numerical_symmetry_branch(fs,n):
    """Detect whether all validated forward solutions are exactly invariant under a
    nonidentity dihedral reflection/rotation, by comparing every connector length."""
    if len(fs)<2:return False
    V=VALL[:n];segs=[x for x in __import__('itertools').combinations(V,2)]
    idx={v:i for i,v in enumerate(V)}
    for mp in gpu_miner.dihedral_permutations(n):
        if all(mp[v]==v for v in mp):continue
        worst=0.0
        for P in fs:
            for a,b in segs:
                aa=mp[a];bb=mp[b]
                x=float(np.linalg.norm(P[idx[a]]-P[idx[b]]));y=float(np.linalg.norm(P[idx[aa]]-P[idx[bb]]))
                worst=max(worst,abs(x-y)/max(1e-9,x,y))
        if worst<1e-7:return True
    return False

def as_hit(t):
 if t[0]=='ang':return ('vang',t[1],t[2])
 if t[0]=='prod':return ('vprod',(t[1],t[2]),(t[3],t[4]))
 if t[0]=='sum':return ('vsum',(t[1],t[2]),(t[3],t[4]))
 if t[0]=='perp':return ('vperp',t[1],t[2])
 if t[0]=='eq':return ('veq',t[1],t[2])
 return (t[0],)+tuple(t[1:])

def as_input(h):
 if h[0]=='vang':return ('ang',h[1],h[2])
 if h[0]=='vprod':return ('prod',h[1][0],h[1][1],h[2][0],h[2][1])
 if h[0]=='vptol':return ('ptol',h[1][0],h[1][1],h[2][0],h[2][1],h[3][0],h[3][1])
 if h[0]=='vsum':return ('sum',h[1][0],h[1][1],h[2][0],h[2][1])
 if h[0]=='veq':return ('eq',h[1],h[2])
 if h[0]=='vperp':return ('perp',h[1],h[2])
 if h[0]=='vpara':return ('para',h[1],h[2])
 if h[0]=='varea':return ('area',h[1],h[2])
 if h[0]=='vareasum':return ('areasum',h[1][0],h[1][1],h[2][0],h[2][1])
 return None

def canon_eq_input(c):
    if c[0] in ('ang','eq','perp','para','area'):return (c[0],)+tuple(sorted([str(x) for x in c[1:]]))
    if c[0]=='sum':return ('sum',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod':return ('prod',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod3':return ('prod3',tuple(sorted([tuple(sorted(c[1:4])),tuple(sorted(c[4:7]))])))
    if c[0]=='ptol':return ('ptol',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])),tuple(sorted([c[5],c[6]])))
    return tuple(map(str,c))
def degenerate_metric_shape(c):
    if c[0] in ('ptol','prod3') and len(set(c[1:]))<len(c[1:]):return True
    if c[0] in ('prod','sum') and len(set(c[1:]))<4:return True
    return False

def trivially_cancellable_target(t):
    if t[0]=='sum':
        return bool({t[1],t[2]}&{t[3],t[4]})
    if t[0]=='prod':
        return bool({t[1],t[2]}&{t[3],t[4]})
    if t[0]=='prod3':
        return bool(set(t[1:4])&set(t[4:7]))
    return False

def same_target(h,t):
 ci=as_input(h)
 return (ci is not None and canon_eq_input(ci)==canon_eq_input(t)) or (h[0]=='vang' and t[0]=='ang' and tuple(sorted([h[1],h[2]]))==tuple(sorted([t[1],t[2]])))
for step in range(100000):
 q1,q2=pairs[rng.randint(len(pairs))]
 # target must involve vertices outside the shared pair in multiple roles; random catalog sample
 t=targets[rng.randint(len(targets))]
 if trivially_cancellable_target(t):continue
 # angle/perpendicular targets have repeatedly collapsed to short cyclic/Brianchon chases; prioritize metric targets
 if t[0] in ('ang','perp'):continue
 key=(q1,q2,t)
 if key in seen:continue
 seen.add(key)
 base=[('cyc4',q1),('cyc4',q2),t]
 try:
  inst=lanevalidate.solve_mixed(base,8,seed=4000+17*step+wid,batch=768,need=6)
 except Exception as e:continue
 if len(inst)<6:continue
 if numerical_symmetry_branch(inst,8):
  print('bwoct',wid,step,q1,q2,t,'solutions',len(inst),'symbase',flush=True);continue
 try:common=scan_world(inst[:6],8)
 except Exception:continue
 # discard target itself and relations trivially implied by cyclicity closure
 basequads=gpu_miner.expected_cyclic_closure_gpu({q1,q2})
 scanconds=[]
 for q in sorted(basequads):
  scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
  for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
 scanconds += base
 # close equal inscribed angles in explicit circles to equal chord lengths, then close
 # those chord equalities back to additional visible inscribed angles
 _ik,_ia,_ie,_it=gpu_miner.input_keys_and_filters(scanconds,8)
 _ce=gpu_miner.cyclic_inscribed_chord_equalities(basequads,_ia,8)
 for _ep in sorted(_ce):scanconds.append(('eq',_ep[0],_ep[1]))
 if _ce:
  _ik,_ia,_ie,_it=gpu_miner.input_keys_and_filters(scanconds,8)
  for _ak in sorted(gpu_miner.cyclic_equal_chord_anglekeys(basequads,_ik,8)):scanconds.append(('ang',_ak[0],_ak[1]))
 _iso=gpu_miner.triangle_isosceles_side_equalities({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'})
 for _ep in sorted(_iso):scanconds.append(('eq',_ep[0],_ep[1]))
 suppseeds=set()
 for q in sorted(basequads):suppseeds |= gpu_miner.cyc_quad_suppkeys_gpu(q)
 anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 _teq=gpu_miner.tangential_even_edge_equalities(scanconds,8)
 for _ep in sorted(_teq):scanconds.append(('eq',_ep[0],_ep[1]))
 _zig=gpu_miner.zigzag_incenter_vertex_equalities(anglefind,8)|gpu_miner.tangential_equal_adjacent_side_vertex_angles(scanconds,8)
 if _zig:
  for _ak in sorted(_zig):scanconds.append(('ang',_ak[0],_ak[1]))
  anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 goods=[]
 for h in sorted(common,key=repr):
  if same_target(h,t):continue
  if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or anglefind(gpu_miner.canonical_angle(h[1]))==anglefind(gpu_miner.canonical_angle(h[2])) or tuple(sorted([gpu_miner.canonical_angle(h[1]),gpu_miner.canonical_angle(h[2])])) in angsuppkeys or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],8)):continue
  if (gpu_miner.additive_product_linear_trivial(scanconds,h,8) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,8) or gpu_miner.lengthsum_linear_trivial(scanconds,h)
   or gpu_miner.multiplicative_trivial(scanconds,h,8) or gpu_miner.additive_product_trivial(scanconds,h,set())
   or gpu_miner.additive_sum_trivial(scanconds,h,set()) or gpu_miner.additive_area_trivial(scanconds,h,8)
   or gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,8)):continue
  if two_center_fan_trivial(scanconds,h):continue
  if gpu_miner.angle_subtraction_trivial(scanconds,h):continue
  if gpu_miner.reflection_symmetry_dimension_trap(base,h,8):continue
  if gpu_miner.directed_angle_chase_trivial(base,basequads,h,8):continue
  ci=as_input(h)
  if ci is None or ci[0]=='para':continue
  if gpu_miner.cyclic_ptol_repackaging(ci,basequads,8):continue
  if gpu_miner.sas_product_in_cyclic_quads(ci,basequads,8):continue
  if ci[0]=='sum' and gpu_miner.tangential_even_edge_equalities([ci],8):continue
  # every vertex materially participates across the three proposed hypotheses
  used=set(q1+q2)
  for x in ci[1:]:used.update(x)
  if len(used)<8:continue
  goods.append((h,ci))
 if not goods:
  print('bwoct',wid,step,q1,q2,t,'solutions',len(inst),'barren',flush=True);continue
 print('bwoct',wid,step,q1,q2,t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 if len(goods)>12:continue
 tried=set()
 def validate_forward(fwd,desc):
  th=as_hit(t)
  if gpu_miner.cyclic_ptol_repackaging(t,basequads,8):return False
  if gpu_miner.sas_product_in_cyclic_quads(t,basequads,8):return False
  if gpu_miner.reflection_symmetry_dimension_trap(fwd,th,8):return False
  if gpu_miner.lengthsum_linear_trivial(list(fwd),th):return False
  _alg=list(fwd)
  for _q in sorted(basequads):
   _alg.append(('ptol',_q[0]+_q[1],_q[2]+_q[3],_q[1]+_q[2],_q[0]+_q[3],_q[0]+_q[2],_q[1]+_q[3]))
  if (gpu_miner.multiplicative_trivial(_alg,th,8) or gpu_miner.additive_product_trivial(_alg,th,set())
   or gpu_miner.additive_sum_trivial(_alg,th,set()) or gpu_miner.additive_area_trivial(_alg,th,8)):return False
  _aug=list(fwd)
  for _ak in sorted(zigzag_inferences(fwd,basequads,8)):_aug.append(('ang',_ak[0],_ak[1]))
  if gpu_miner.directed_angle_chase_trivial(_aug,basequads,th,8):return False
  key=tuple(map(str,fwd))
  if key in tried:return False
  tried.add(key)
  try:
   fs=lanevalidate.solve_mixed(fwd,8,seed=7000+step,batch=768,need=4)
  except Exception:return False
  if len(fs)<4:return False
  res=[eval_target(P,t) for P in fs]
  if max(map(abs,res))>=2e-7:
   print('  bwreject',desc,'res',round(max(map(abs,res)),4),flush=True);return False
  if numerical_symmetry_branch(fs,8):
   print('  bwsymbranch',desc,'target',t,flush=True);return False
  # Brianchon-only necessity screen: replace the metric incircle by bare concurrence

  if not (isinstance(desc,tuple) and desc and desc[0]=='pair'):
   try:
    amb=lanevalidate.solve_mixed(fwd[:-1],8,seed=9800+step,batch=640,need=5)
    if len(amb)>=4 and gpu_miner.ambient_ratio_repackaging(amb,fwd[-1],th):
     print('  ambientrepackage',desc,'target',t,flush=True);return False
   except Exception:pass
  # of the three main diagonals in an otherwise free hexagon. If the target still holds
  # on independent branches, tangentiality is only being used through Brianchon.
  try:
   bvals=[]
   bc=[('conc3','AD','BE','CF')]+list(fwd)
   for sd in range(2):
    try:zz=lanevalidate.solve_generic(bc,8,seed=9600+41*sd+step,batch=512,need=2)
    except Exception:continue
    bvals += [eval_target(P,t) for P in zz]
   if len(bvals)>=3 and max(map(abs,bvals))<2e-7:
    print('  bwbrianchononly',desc,'target',t,flush=True);return False
  except Exception:pass
  decoy=False;relaxinfo=[]
  for kk in range(len(fwd)):
   sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
   for sd in range(2):
    try:zz=lanevalidate.solve_mixed(sub,8,seed=9100+37*sd+step,batch=512,need=2)
    except Exception:continue
    vals += [eval_target(P,t) for P in zz]
   relaxinfo.append((kk,vals))
   if vals and max(map(abs,vals))<2e-7:decoy=True;break
  if decoy:
   print('  bwdecoy',desc,'target',t,'hyp',kk,flush=True);return False
  rec={'base':base,'input':desc,'hit':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd}
  out.append(rec);pickle.dump(out,open('bwoct%d_hits.pkl'%wid,'wb'))
  print('  BWOCT-CAND',desc,'target',t,'res',max(map(abs,res)),'n',len(fs),flush=True)
  return True
 # first try single backward relations; pairs involving an already sufficient single are redundant
 singlesuccess=set()
 for h,ci in goods[:4]:
  if validate_forward([('cyc4',q1),('cyc4',q2),ci],ci):singlesuccess.add(canon_eq_input(ci))
 # then try pairs: two independent backward observations can jointly pin down the inverse locus
 from itertools import combinations
 for (h1,c1),(h2,c2) in combinations(goods[:5],2):
  if canon_eq_input(c1) in singlesuccess or canon_eq_input(c2) in singlesuccess:continue
  if canon_eq_input(c1)==canon_eq_input(c2):continue
  if c1[0]=='ang' and c2[0]=='ang':
   if gpu_miner.directed_angle_chase_trivial([('cyc4',q1),('cyc4',q2),c1],basequads,('vang',c2[1],c2[2]),8):continue
  validate_forward([('cyc4',q1),('cyc4',q2),c1,c2],('pair',c1,c2))
