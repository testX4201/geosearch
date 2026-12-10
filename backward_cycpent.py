"""Backward invention in cyclic hexagons carrying an auxiliary point P defined by
several perpendicularity constraints. This mines finite USA-TST-style coupled mechanisms."""
import sys,pickle
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import gpu_miner
from gpu_miner import VALL
from cycperp_solver import solve_cycperp as solve_cycpoint
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(551+wid)
V=VALL[:5];n=5

def scan_world(inst,n):
 vv=[gpu_miner.vertex_angle_concyc(P,n,set(),set())|gpu_miner.vertex_relations(P,n,set(),set())|gpu_miner.vertex_product_relations(P,n,set(),set())|gpu_miner.vertex_prod3_relations(P,n,set(),set())|gpu_miner.vertex_ptol_relations(P,n,set(),set())|gpu_miner.vertex_area_sum_relations(P,n,set(),set(),set()) for P,M in inst]
 return set.intersection(*vv)
def numerical_symmetry_branch(fs,n):
 if len(fs)<2:return False
 segs=[x for x in __import__('itertools').combinations(VALL[:n],2)];idx={v:i for i,v in enumerate(VALL[:n])}
 for mp in gpu_miner.dihedral_permutations(n):
  if all(mp[v]==v for v in mp):continue
  worst=0.0
  for P,M in fs:
   for a,b in segs:
    aa=mp[a];bb=mp[b];x=np.linalg.norm(P[idx[a]]-P[idx[b]]);y=np.linalg.norm(P[idx[aa]]-P[idx[bb]])
    worst=max(worst,abs(x-y)/max(1e-9,x,y))
  if worst<1e-7:return True
 return False
def as_hit(t):
 if t[0]=='ang':return ('vang',t[1],t[2])
 if t[0]=='prod':return ('vprod',(t[1],t[2]),(t[3],t[4]))
 if t[0]=='sum':return ('vsum',(t[1],t[2]),(t[3],t[4]))
 if t[0]=='perp':return ('vperp',t[1],t[2])
 if t[0]=='eq':return ('veq',t[1],t[2])
 if t[0]=='ptol':return ('vptol',(t[1],t[2]),(t[3],t[4]),(t[5],t[6]))
 if t[0]=='prod3':return ('vprod3',(t[1],t[2],t[3]),(t[4],t[5],t[6]))
 if t[0]=='area':return ('varea',t[1],t[2])
 return (t[0],)+tuple(t[1:])
def as_input(h):
 if h[0]=='vang':return ('ang',h[1],h[2])
 if h[0]=='vprod':return ('prod',h[1][0],h[1][1],h[2][0],h[2][1])
 if h[0]=='vptol':return ('ptol',h[1][0],h[1][1],h[2][0],h[2][1],h[3][0],h[3][1])
 if h[0]=='vsum':return ('sum',h[1][0],h[1][1],h[2][0],h[2][1])
 if h[0]=='veq':return ('eq',h[1],h[2])
 if h[0]=='vperp':return ('perp',h[1],h[2])
 if h[0]=='varea':return ('area',h[1],h[2])
 if h[0]=='vareasum':return ('areasum',h[1][0],h[1][1],h[2][0],h[2][1])
 return None
def eval_target(P,t):return float(target_res(P,as_hit(t)))
def canon_eq_input(c):
    if c[0] in ('ang','eq','perp','para','area'):return (c[0],)+tuple(sorted([str(x) for x in c[1:]]))
    if c[0]=='sum':return ('sum',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod':return ('prod',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod3':return ('prod3',tuple(sorted([tuple(sorted(c[1:4])),tuple(sorted(c[4:7]))])))
    if c[0]=='ptol':return ('ptol',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])),tuple(sorted([c[5],c[6]])))
    return tuple(map(str,c))
def same_target(h,t):
 ci=as_input(h)
 return ci is not None and canon_eq_input(ci)==canon_eq_input(t)
def trivially_cancellable_target(t):
 if t[0] in ('sum','prod'):return bool({t[1],t[2]}&{t[3],t[4]})
 if t[0]=='prod3':return bool(set(t[1:4])&set(t[4:7]))
 return False


def circular_gaps(P):
 th=np.arctan2(P[:,1],P[:,0])
 area=float(np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1)))
 if area>=0:return (np.roll(th,-1)-th)%(2*np.pi)
 return (th-np.roll(th,-1))%(2*np.pi)

def eval_cond_simple(P,c):
 try:return abs(eval_target(P,c))
 except Exception:return 1e9

def arc_branch_artifact(fs,inputdesc,target,n=5):
 """Reject cyclic metric hits whose solutions lie on a low-coefficient arc relation
 where input and target already hold without the perpendicularity constraints."""
 if len(fs)<3:return False
 G=[]
 for P,M in fs[:6]:
  if abs(np.linalg.norm(P[0])-np.linalg.norm(P[1]))>1e-5:return False
  G.append(circular_gaps(P))
 G=np.array(G)
 best=None
 import itertools,math
 for c in itertools.product(range(-3,4),repeat=n):
  if all(x==0 for x in c) or len(set(c))==1 or sum(map(abs,c))>8:continue
  if sum(c)==n*3 or sum(c)==-n*3:continue
  vals=G@np.array(c)
  z=np.exp(1j*vals);mu=z.mean()
  if abs(mu)>1-2e-8:
   q=float(np.angle(mu))
   # normalize sign for deterministic reporting
   cc=list(c)
   if next(x for x in cc if x)<0:cc=[-x for x in cc];q=-q
   best=(np.array(cc,float),q,1-abs(mu))
   break
 if best is None:return False
 c,q,dev=best
 A=np.vstack([c,np.ones(n)]);b=np.array([q,2*np.pi])
 Minv=np.linalg.inv(A@A.T)
 ok=0;maxin=maxout=0.0
 rr=np.random.RandomState(1234)
 inconds=[]
 if isinstance(inputdesc,tuple) and inputdesc and inputdesc[0]=='pair':inconds=list(inputdesc[1:])
 elif isinstance(inputdesc,tuple):inconds=[inputdesc]
 if not inconds or any(x[0] not in ('prod','sum','ptol','prod3','eq') for x in inconds):return False
 for _ in range(300):
  g=rr.dirichlet(np.ones(n))*2*np.pi
  g=g-A.T@(Minv@(A@g-b))
  if np.min(g)>0.015:
   th=np.r_[0,np.cumsum(g)[:-1]]
   P=np.c_[np.cos(th),np.sin(th)]
   maxin=max(maxin,max(eval_cond_simple(P,x) for x in inconds))
   maxout=max(maxout,eval_cond_simple(P,target))
   ok+=1
   if ok>=5:break
 if ok>=5 and maxin<2e-8 and maxout<2e-8:
  print('  bwcpentarcbranch',inputdesc,'target',target,'coeff',c.astype(int).tolist(),'qdeg',round(np.degrees(q),6),'maxin',maxin,'maxout',maxout,flush=True)
  return True
 return False

# homogeneous perpendicularity patterns: at vertex i, MP_i perpendicular to P_{i+a}P_{i+b}
patterns=[]
for a,b in [(-1,1),(-2,1),(-1,2),(-2,2),(1,2),(2,3)]:
 for k in (3,4):
  for sub in __import__('itertools').combinations(range(5),k):
   conds=[]
   for i in sub:
    aa=(i+a)%5;bb=(i+b)%5
    if len({i,aa,bb})<3 or aa==bb:continue
    conds.append(('pperp',V[i],V[aa]+V[bb]))
   if len(conds)==k:patterns.append(tuple(conds))
patterns=sorted(set(patterns))
# metric/nonlinear target catalog; angles retained but heavily filtered by universal cyclicity
segs=[''.join(x) for x in __import__('itertools').combinations(V,2)]
pairkeys=[tuple(sorted(x)) for x in __import__('itertools').combinations(segs,2)]
targets=[]
for p1,p2 in __import__('itertools').combinations(pairkeys,2):
 if len(set(''.join(p1+p2)))>=5 and not set(p1)&set(p2):targets.append(('prod',p1[0],p1[1],p2[0],p2[1]))
for s1,s2 in __import__('itertools').combinations(segs,2):
 if len(set(s1+s2))>=4:targets.append(('perp',s1,s2))
while len([x for x in targets if x[0]=='sum'])<500:
 a,b,c,d=[segs[int(i)] for i in rng.randint(0,len(segs),4)]
 if len(set(a+b+c+d))>=5:targets.append(('sum',a,b,c,d))
while len([x for x in targets if x[0]=='ptol'])<650:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))==5:targets.append(('ptol',)+tuple(ss))
while len([x for x in targets if x[0]=='prod3'])<450:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))==5:targets.append(('prod3',)+tuple(ss))
print('bwcpent start',wid,'patterns',len(patterns),'targets',len(targets),flush=True)
allquads={''.join(q) for q in __import__('itertools').combinations(V,4)}
out=[];seen=set()
for step in range(100000):
 pat=patterns[rng.randint(len(patterns))];t=targets[rng.randint(len(targets))]
 if trivially_cancellable_target(t):continue
 key=(pat,t)
 if key in seen:continue
 seen.add(key)
 base=list(pat)+[t]
 try:inst=solve_cycpoint(base,5,seed=3000+17*step+wid,batch=640,need=6)
 except Exception:continue
 if len(inst)<6:continue
 if numerical_symmetry_branch(inst,5):
  print('bwcpent',wid,step,len(pat),t,'solutions',len(inst),'symbase',flush=True);continue
 try:common=scan_world(inst[:6],5)
 except Exception:continue
 scanconds=[]
 for q in sorted(allquads):
  scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
  for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
 scanconds += [c for c in base if c[0]!='pperp']
 _iso=gpu_miner.triangle_isosceles_side_equalities({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'})
 for _ep in sorted(_iso):scanconds.append(('eq',_ep[0],_ep[1]))
 suppseeds=set()
 for q in sorted(allquads):suppseeds |= gpu_miner.cyc_quad_suppkeys_gpu(q)
 anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 goods=[]
 for h in sorted(common,key=repr):
  if same_target(h,t):continue
  if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or anglefind(gpu_miner.canonical_angle(h[1]))==anglefind(gpu_miner.canonical_angle(h[2])) or tuple(sorted([gpu_miner.canonical_angle(h[1]),gpu_miner.canonical_angle(h[2])])) in angsuppkeys or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],5)):continue
  if gpu_miner.additive_product_linear_trivial(scanconds,h,5) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,5):continue
  if gpu_miner.angle_subtraction_trivial(scanconds,h):continue
  if gpu_miner.reflection_symmetry_dimension_trap(scanconds,h,5):continue
  if gpu_miner.directed_angle_chase_trivial(scanconds,allquads,h,5):continue
  ci=as_input(h)
  if ci is None:continue
  if gpu_miner.cyclic_ptol_repackaging(ci,allquads,5):continue
  if ci[0]=='ang':continue
  used=set()
  for c in pat:
   used.update(c[1]);used.update(c[2])
  for x in ci[1:]:used.update(x)
  if len(used)<5:continue
  goods.append((h,ci))
 if not goods:
  print('bwcpent',wid,step,len(pat),t,'solutions',len(inst),'barren',flush=True);continue
 print('bwcpent',wid,step,len(pat),t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 if len(goods)>80:
  from collections import Counter
  cc=Counter(g[0] for g in goods)
  print('  explosion',cc,'examples',goods[:8],flush=True)
  continue
 tried=set()
 def validate_forward(fwd,desc):
  th=as_hit(t)
  if gpu_miner.cyclic_ptol_repackaging(t,allquads,5):return False
  if gpu_miner.reflection_symmetry_dimension_trap([c for c in fwd if c[0]!='pperp'],th,5):return False
  fscan=[]
  for q in sorted(allquads):
   fscan.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
   for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):fscan.append(('ang',ak[0],ak[1]))
  fscan += [c for c in fwd if c[0]!='pperp']
  if gpu_miner.directed_angle_chase_trivial(fscan,allquads,th,5):return False
  key=tuple(map(str,fwd))
  if key in tried:return False
  tried.add(key)
  try:fs=solve_cycpoint(fwd,5,seed=7000+step,batch=640,need=4)
  except Exception:return False
  if len(fs)<4:return False
  res=[eval_target(P,t) for P,M in fs]
  if max(map(abs,res))>=2e-7:
   print('  bwcpentreject',desc,'res',round(max(map(abs,res)),4),flush=True);return False
  if numerical_symmetry_branch(fs,5):
   print('  bwcpentsymbranch',desc,'target',t,flush=True);return False
  if arc_branch_artifact(fs,desc,t,5):return False
  decoy=False;relaxinfo=[]
  for kk in range(len(fwd)):
   sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
   for sd in range(2):
    try:zz=solve_cycpoint(sub,5,seed=9100+37*sd+step,batch=448,need=2)
    except Exception:continue
    vals += [eval_target(P,t) for P,M in zz]
   relaxinfo.append((kk,vals))
   if vals and max(map(abs,vals))<2e-7:decoy=True;break
  if decoy:
   print('  bwcpentdecoy',desc,'target',t,'hyp',kk,flush=True);return False
  rec={'base':base,'input':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd,'pattern':pat}
  out.append(rec);pickle.dump(out,open('bwcpent%d_hits.pkl'%wid,'wb'))
  print('  BWCP-CAND',desc,'target',t,'res',max(map(abs,res)),'n',len(fs),'pattern',pat,flush=True)
  return True
 singlesuccess=set()
 for h,ci in goods[:4]:
  if validate_forward(list(pat)+[ci],ci):singlesuccess.add(canon_eq_input(ci))
 from itertools import combinations
 for (h1,c1),(h2,c2) in combinations(goods[:5],2):
  if canon_eq_input(c1) in singlesuccess or canon_eq_input(c2) in singlesuccess:continue
  if canon_eq_input(c1)==canon_eq_input(c2):continue
  validate_forward(list(pat)+[c1,c2],('pair',c1,c2))
