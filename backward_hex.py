"""Backward-invention scan for tangential hexagons with two distinct overlapping circumcircles.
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
V=VALL[:6]
# distinct-circle quadruple pairs: intersection exactly 2, union all 6
pairs=[]
for q1 in __import__('itertools').combinations(range(6),4):
 for q2 in __import__('itertools').combinations(range(6),4):
  if q1>=q2:continue
  if len(set(q1)&set(q2))==2 and len(set(q1)|set(q2))==6:
   pairs.append((''.join(V[i] for i in q1),''.join(V[i] for i in q2)))
# target catalog: angle, product, and Ptolemy couplings using all/most vertices
segs=[''.join(x) for x in __import__('itertools').combinations(V,2)]
angs=[gpu_miner.canonical_angle(''.join(x)) for x in __import__('itertools').permutations(V,3)]
angs=sorted(set(a for a in angs if len(set(a))==3))
targets=[]
# random-ish broad catalog, not exhaustive
for a,b in __import__('itertools').combinations(angs,2):
 if len(set(a+b))>=5:targets.append(('ang',a,b))
pairkeys=[tuple(sorted(x)) for x in __import__('itertools').combinations(segs,2)]
for p1,p2 in __import__('itertools').combinations(pairkeys,2):
 if len(set(p1+p2))>=5 and not set(p1)&set(p2):targets.append(('prod',p1[0],p1[1],p2[0],p2[1]))
print('bwhex start',wid,'pairs',len(pairs),'targets',len(targets),flush=True)
out=[]
seen=set()

def eval_target(P,t):
 if t[0]=='ang':return float(target_res(P,('vang',t[1],t[2])))
 if t[0]=='prod':return float(target_res(P,('vprod',(t[1],t[2]),(t[3],t[4]))))
 return float(target_res(P,t))

def scan_world(inst,n):
 vv=[gpu_miner.vertex_relations(P,n,set(),set())|gpu_miner.vertex_product_relations(P,n,set(),set())|gpu_miner.vertex_ptol_relations(P,n,set(),set())|gpu_miner.vertex_area_sum_relations(P,n,set(),set(),set()) for P in inst]
 return set.intersection(*vv)
def as_input(h):
 if h[0]=='vang':return ('ang',h[1],h[2])
 if h[0]=='vprod':return ('prod',h[1][0],h[1][1],h[2][0],h[2][1])
 if h[0]=='vptol':return ('ptol',h[1][0],h[1][1],h[2][0],h[2][1],h[3][0],h[3][1])
 if h[0]=='vsum':return ('sum',h[1][0],h[1][1],h[2][0],h[2][1])
 return None
def same_target(h,t):
 return as_input(h)==t or (h[0]=='vang' and t[0]=='ang' and tuple(sorted([h[1],h[2]]))==tuple(sorted([t[1],t[2]])))
for step in range(100000):
 q1,q2=pairs[rng.randint(len(pairs))]
 # target must involve vertices outside the shared pair in multiple roles; random catalog sample
 t=targets[rng.randint(len(targets))]
 key=(q1,q2,t)
 if key in seen:continue
 seen.add(key)
 base=[('cyc4',q1),('cyc4',q2),t]
 try:
  inst=lanevalidate.solve_mixed(base,6,seed=4000+17*step+wid,batch=520,need=10)
 except Exception as e:continue
 if len(inst)<6:continue
 try:common=scan_world(inst[:8],6)
 except Exception:continue
 # discard target itself and relations trivially implied by cyclicity closure
 basequads=gpu_miner.expected_cyclic_closure_gpu({q1,q2})
 scanconds=[]
 for q in sorted(basequads):
  scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
  for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
 scanconds += base
 goods=[]
 for h in sorted(common,key=repr):
  if same_target(h,t):continue
  if h[0]=='vang' and gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]):continue
  if gpu_miner.additive_product_linear_trivial(scanconds,h,6):continue
  ci=as_input(h)
  if ci is None:continue
  # every vertex materially participates across the three proposed hypotheses
  used=set(q1+q2)
  for x in ci[1:]:used.update(x)
  if len(used)<6:continue
  goods.append((h,ci))
 if not goods:
  print('bwhex',wid,step,q1,q2,t,'solutions',len(inst),'barren',flush=True);continue
 print('bwhex',wid,step,q1,q2,t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 for h,ci in goods[:4]:
  fwd=[('cyc4',q1),('cyc4',q2),ci]
  try:
   fs=lanevalidate.solve_mixed(fwd,6,seed=7000+step,batch=520,need=5)
  except Exception:continue
  if len(fs)<3:continue
  res=[eval_target(P,t) for P in fs]
  if max(res)<2e-7:
   rec={'base':base,'input':ci,'hit':h,'target':t,'res':res,'step':step}
   out.append(rec);pickle.dump(out,open('bwhex%d_hits.pkl'%wid,'wb'))
   print('  BW-CAND',ci,'=>',h,'target',t,'res',max(res),'n',len(fs),flush=True)
  else:print('  bwreject',ci,'res',round(max(res),4),flush=True)
