"""Backward invention in cyclic hexagons carrying an auxiliary point P defined by
an intersection-defined auxiliary point and one spiral-similarity coupling."""
import sys,pickle
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import gpu_miner
from gpu_miner import VALL
from cycpoint_miner import solve_cycpoint
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(551+wid)
V=VALL[:6];n=6

def scan_world(inst,n):
 vv=[gpu_miner.vertex_angle_concyc(P,n,set(),set())|gpu_miner.vertex_relations(P,n,set(),set())|gpu_miner.vertex_product_relations(P,n,set(),set())|gpu_miner.vertex_prod3_relations(P,n,set(),set())|gpu_miner.vertex_ptol_relations(P,n,set(),set())|gpu_miner.vertex_area_sum_relations(P,n,set(),set(),set()) for P,M in inst]
 base=set.intersection(*vv)
 # auxiliary-point metric scan: exact length/product/sum relations involving X.
 import itertools
 segs=[''.join(x) for x in itertools.combinations(VALL[:n],2)]+['X'+v for v in VALL[:n]]
 tables=[]
 for P,M in inst:
  def lp(ch):return M if ch=='X' else P[VALL[:n].index(ch)]
  def ln(ss):return float(np.linalg.norm(lp(ss[0])-lp(ss[1])))
  tables.append({s:ln(s) for s in segs})
 xrels=set();tol=2e-6
 for a,b in itertools.combinations(segs,2):
  if 'X' not in a+b:continue
  if max(abs(tb[a]-tb[b]) for tb in tables)<tol:xrels.add(('xeq',a,b))
 mono=[]
 for a,b in itertools.combinations_with_replacement(segs,2):mono.append((a,b))
 for i,(a,b) in enumerate(mono):
  for c,d in mono[i+1:]:
   if len({a,b,c,d})<4:continue
   if 'X' not in a+b+c+d:continue
   if max(abs(tb[a]*tb[b]-tb[c]*tb[d]) for tb in tables)<tol:
    p=tuple(sorted([a,b]));q=tuple(sorted([c,d]))
    if p>q:p,q=q,p
    xrels.add(('xprod',p[0],p[1],q[0],q[1]))
 pairs=list(itertools.combinations(segs,2))
 for i,(a,b) in enumerate(pairs):
  for c,d in pairs[i+1:]:
   if len({a,b,c,d})<4:continue
   if 'X' not in a+b+c+d:continue
   if max(abs(tb[a]+tb[b]-tb[c]-tb[d]) for tb in tables)<tol:
    p=tuple(sorted([a,b]));q=tuple(sorted([c,d]))
    if p>q:p,q=q,p
    xrels.add(('xsum',p[0],p[1],q[0],q[1]))
 return base|xrels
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
 if h[0] in ('xeq','xprod','xsum','xptol'):return h
 return None
def eval_target(P,t):return float(target_res(P,as_hit(t)))

def canon_seg(s):
    if 'X' in s:return 'X'+''.join(sorted(s.replace('X','')))
    return ''.join(sorted(s))
def spiral_trivial_xrelation(pat,ci):
    if ci[0] not in ('xprod','xeq'):return False
    def key4(a,b,c,d):
        p=tuple(sorted([canon_seg(a),canon_seg(b)]));q=tuple(sorted([canon_seg(c),canon_seg(d)]))
        return tuple(sorted([p,q]))
    if ci[0]=='xprod':ck=key4(ci[1],ci[2],ci[3],ci[4])
    else:ck=None
    for c in pat:
        if c[0]!='spir':continue
        a,b=c[1][0],c[1][1];d,e=c[2][0],c[2][1]
        source=canon_seg(a+b);target=canon_seg(d+e)
        trivial=[]
        # target/source similarity ratio equals XD/XA and XE/XB
        for x,y in [(d,a),(e,b)]:
            trivial.append(key4('X'+x,source,'X'+y,target))
        # equality of the two endpoint ratios
        trivial.append(key4('X'+d,'X'+b,'X'+e,'X'+a))
        if ck in trivial:return True
    return False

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

# intersection-plus-spiral patterns: X is the intersection of two vertex connector
# lines (a construction, not a metric hypothesis), and is additionally the direct
# spiral center sending one chord onto another.
def rand_chord(rng):
    vs=list(rng.permutation(6)[:2])
    return ''.join(sorted(V[vs[0]]+V[vs[1]]))
connectors=[''.join(x) for x in __import__('itertools').combinations(V,2)]
linepairs=[]
for l1,l2 in __import__('itertools').combinations(connectors,2):
    if len(set(l1+l2))==4:linepairs.append((l1,l2))
def rand_spiral(rng):
    vs=list(rng.permutation(6)[:4])
    return ('spir',V[vs[0]]+V[vs[1]],V[vs[2]]+V[vs[3]])
patterns=[];pst=set();tries=0
while len(patterns)<180 and tries<30000:
    tries+=1
    l1,l2=linepairs[rng.randint(len(linepairs))]
    sp=rand_spiral(rng)
    used=set(l1+l2+sp[1]+sp[2])
    if len(used)<6:continue
    pat=(('pcon',l1),('pcon',l2),sp)
    key=(tuple(sorted([pat[0],pat[1]])),pat[2])
    if key in pst:continue
    pst.add(key);patterns.append(pat)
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
 if len(set(''.join(ss)))==6:targets.append(('ptol',)+tuple(ss))
while len([x for x in targets if x[0]=='prod3'])<450:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))==6:targets.append(('prod3',)+tuple(ss))
print('bxm start',wid,'patterns',len(patterns),'targets',len(targets),flush=True)
allquads={''.join(q) for q in __import__('itertools').combinations(V,4)}
out=[];seen=set()
for step in range(100000):
 pat=patterns[rng.randint(len(patterns))];t=targets[rng.randint(len(targets))]
 if trivially_cancellable_target(t):continue
 key=(pat,t)
 if key in seen:continue
 seen.add(key)
 base=list(pat)+[t]
 try:inst=solve_cycpoint(base,6,seed=3000+17*step+wid,batch=640,need=6)
 except Exception:continue
 if len(inst)<6:continue
 if numerical_symmetry_branch(inst,6):
  print('bxm',wid,step,len(pat),t,'solutions',len(inst),'symbase',flush=True);continue
 try:common=scan_world(inst[:6],6)
 except Exception:continue
 scanconds=[]
 for q in sorted(allquads):
  scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
  for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
 scanconds += [c for c in base if c[0]!='spir']
 _iso=gpu_miner.triangle_isosceles_side_equalities({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'})
 for _ep in sorted(_iso):scanconds.append(('eq',_ep[0],_ep[1]))
 suppseeds=set()
 for q in sorted(allquads):suppseeds |= gpu_miner.cyc_quad_suppkeys_gpu(q)
 anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 goods=[]
 for h in sorted(common,key=repr):
  if same_target(h,t):continue
  if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or anglefind(gpu_miner.canonical_angle(h[1]))==anglefind(gpu_miner.canonical_angle(h[2])) or tuple(sorted([gpu_miner.canonical_angle(h[1]),gpu_miner.canonical_angle(h[2])])) in angsuppkeys or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],6)):continue
  if not h[0].startswith('x') and (gpu_miner.additive_product_linear_trivial(scanconds,h,6) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,6)):continue
  if gpu_miner.angle_subtraction_trivial(scanconds,h):continue
  if gpu_miner.reflection_symmetry_dimension_trap(scanconds,h,6):continue
  if gpu_miner.directed_angle_chase_trivial(scanconds,allquads,h,6):continue
  ci=as_input(h)
  if ci is None:continue
  if gpu_miner.cyclic_ptol_repackaging(ci,allquads,6):continue
  if spiral_trivial_xrelation(pat,ci):continue
  if ci[0]=='ang':continue
  used=set()
  for c in pat:
   used.update(c[1])
   if len(c)>2:used.update(c[2])
  for x in ci[1:]:used.update(x)
  if len(used)<6:continue
  goods.append((h,ci))
 if not goods:
  print('bxm',wid,step,len(pat),t,'solutions',len(inst),'barren',flush=True);continue
 print('bxm',wid,step,len(pat),t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 if len(goods)>12:
  from collections import Counter
  cc=Counter(g[0] for g in goods)
  print('  explosion',cc,'examples',goods[:8],flush=True)
  continue
 tried=set()
 def validate_forward(fwd,desc):
  th=as_hit(t)
  if gpu_miner.cyclic_ptol_repackaging(t,allquads,6):return False
  if gpu_miner.reflection_symmetry_dimension_trap([c for c in fwd if c[0]!='spir'],th,6):return False
  fscan=[]
  for q in sorted(allquads):
   fscan.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
   for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):fscan.append(('ang',ak[0],ak[1]))
  fscan += [c for c in fwd if c[0]!='spir']
  if gpu_miner.directed_angle_chase_trivial(fscan,allquads,th,6):return False
  key=tuple(map(str,fwd))
  if key in tried:return False
  tried.add(key)
  try:fs=solve_cycpoint(fwd,6,seed=7000+step,batch=640,need=4)
  except Exception:return False
  if len(fs)<4:return False
  res=[eval_target(P,t) for P,M in fs]
  if max(res)>=2e-7:
   print('  bxmreject',desc,'res',round(max(res),4),flush=True);return False
  if numerical_symmetry_branch(fs,6):
   print('  bxmsymbranch',desc,'target',t,flush=True);return False
  if not (isinstance(desc,tuple) and desc and desc[0]=='pair'):
   try:
    amb=solve_cycpoint(fwd[:-1],6,seed=9800+step,batch=640,need=5)
    if len(amb)>=4 and gpu_miner.ambient_ratio_repackaging([P for P,M in amb],fwd[-1],th):
     print('  bxmambientrepackage',desc,'target',t,flush=True);return False
   except Exception:pass
  decoy=False;relaxinfo=[]
  for kk in range(len(fwd)):
   if fwd[kk][0]=='pcon':continue
   sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
   for sd in range(2):
    try:zz=solve_cycpoint(sub,6,seed=9100+37*sd+step,batch=448,need=2)
    except Exception:continue
    vals += [eval_target(P,t) for P,M in zz]
   relaxinfo.append((kk,vals))
   if vals and max(vals)<2e-7:decoy=True;break
  if decoy:
   print('  bxmdecoy',desc,'target',t,'hyp',kk,flush=True);return False
  rec={'base':base,'input':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd,'pattern':pat}
  out.append(rec);pickle.dump(out,open('bxm%d_hits.pkl'%wid,'wb'))
  print('  BWCP-CAND',desc,'target',t,'res',max(res),'n',len(fs),'pattern',pat,flush=True)
  return True
 singlesuccess=set()
 for h,ci in goods[:4]:
  if validate_forward(list(pat)+[ci],ci):singlesuccess.add(canon_eq_input(ci))
 from itertools import combinations
 for (h1,c1),(h2,c2) in combinations(goods[:5],2):
  if canon_eq_input(c1) in singlesuccess or canon_eq_input(c2) in singlesuccess:continue
  if canon_eq_input(c1)==canon_eq_input(c2):continue
  validate_forward(list(pat)+[c1,c2],('pair',c1,c2))
