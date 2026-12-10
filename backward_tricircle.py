"""Backward invention in free hexagons carrying three pairwise-overlapping cyclic quadruples.
The three circles arise from a partition of the six vertices into opposite omitted pairs,
so no two share three vertices and all six vertices participate in a non-bicentric circle lattice."""
import sys,time,pickle,os
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np,itertools
import lanevalidate,gpu_miner
from gpu_miner import VALL
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(1917+wid)
V=VALL[:6]
# complementary-pair triples: each circle omits one pair from a perfect matching.
# The three quadruples pairwise intersect in exactly two vertices and cover all six.
def matchings(items):
    if not items:
        yield []
    else:
        a=items[0]
        for i in range(1,len(items)):
            b=items[i];rest=items[1:i]+items[i+1:]
            for mm in matchings(rest):yield [(a,b)]+mm
triples=[]
for mm in matchings(list(range(6))):
    qs=[]
    for a,b in mm:
        omit={a,b};qs.append(''.join(V[i] for i in range(6) if i not in omit))
    triples.append(tuple(sorted(qs)))
triples=sorted(set(triples))
# Convex-order realizability filter: random-circle experiments show that only
# the fully crossing matching and one 3-element rotation orbit admit noncyclic
# convex six-intersection configurations. The other 11 matchings collapse to
# fully cyclic solutions, producing tautological inscribed-angle explosions.
REALIZABLE_MM={
 ((0,3),(1,4),(2,5)),
 ((0,1),(2,5),(3,4)),
 ((0,3),(1,2),(4,5)),
 ((0,5),(1,4),(2,3)),
}
def mm_for_triple(tr):
 qq=[set(q) for q in tr];out=[]
 for i in range(3):
  common=sorted(set(range(6))-set(V.index(ch) for ch in tr[i]))
  out.append(tuple(common))
 return tuple(sorted(out))
def realizable_triple(tr):
 # recover omitted pairs directly; each circle omits exactly one complementary pair
 pairs=[]
 for q in tr:
  omitted=sorted(set(range(6))-set(V.index(ch) for ch in q))
  pairs.append(tuple(omitted))
 return tuple(sorted(pairs)) in REALIZABLE_MM
triples=[tr for tr in triples if realizable_triple(tr)]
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
 if len(set(''.join(p1+p2)))>=5 and not set(p1)&set(p2):targets.append(('prod',p1[0],p1[1],p2[0],p2[1]))
# additional nonlinear/metric target couplings; sampled broadly rather than exhaustively
for s1,s2 in __import__('itertools').combinations(segs,2):
 if len(set(s1+s2))>=4:targets.append(('perp',s1,s2))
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
 if len(set(''.join(ss)))==6:targets.append(('ptol',)+tuple(ss))
while len([x for x in targets if x[0]=='prod3'])<700:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))==6:targets.append(('prod3',)+tuple(ss))
for t1,t2 in __import__('itertools').combinations(tris,2):
 if len(set(t1+t2))>=5:targets.append(('area',t1,t2))
print('bwtri start',wid,'triples',len(triples),'targets',len(targets),flush=True)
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

def zigzag_inferences_unused(conds,basequads,n=6):
    """Vertex-angle equalities forced by the incenter perpendicular-bisector mechanism."""
    keys={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='ang'}
    supp=set()
    for q in basequads:
        for ak in gpu_miner.cyc_quad_anglekeys_gpu(q):keys.add(tuple(sorted(ak)))
        supp |= gpu_miner.cyc_quad_suppkeys_gpu(q)
    af,_=gpu_miner.angle_eq_supp_closure(keys,supp)
    return gpu_miner.zigzag_incenter_vertex_equalities(af,n)|gpu_miner.tangential_equal_adjacent_side_vertex_angles(conds,n)


def forced_extra_cyclic_quads(inst,basequads,n=6):
    """Detect hidden collapse of the backward locus to additional cyclicity.
    In the three-circle lattice such a collapse makes every later metric/angle
    relation a disguised theorem about a larger cyclic polygon."""
    import itertools
    VV=VALL[:n];out=[]
    def cycres(P,q):
        rows=[]
        for ch in q:
            x,y=P[VV.index(ch)];rows.append([x,y,x*x+y*y,1.0])
        return float(np.linalg.det(np.array(rows)))
    for qi in itertools.combinations(range(n),4):
        q=''.join(VV[i] for i in qi)
        if q in basequads:continue
        scale=max(np.linalg.norm(P[i]-P[j]) for P in inst for i in range(n) for j in range(i+1,n))
        # determinant scales as length^4; generous relative threshold
        if max(abs(cycres(P,q))/max(1e-9,scale**4) for P in inst)<1e-7:out.append(q)
    return out



# Constructive seeds for noncyclic three-circle lattice configurations.
# Generic least-squares seeds are overwhelmingly attracted to the fully cyclic
# sublattice; seeds built directly from three pairwise intersecting circles
# sample the genuine noncyclic convex branches.
_LATTICE_POOLS={}
def _circle_intersections(c0,r0,c1,r1):
    d=np.linalg.norm(c1-c0)
    if d<1e-9 or d>r0+r1 or d<abs(r0-r1):return None
    a=(r0*r0-r1*r1+d*d)/(2*d);h2=r0*r0-a*a
    if h2<-1e-8:return None
    h=np.sqrt(max(0,h2));p=c0+a*(c1-c0)/d
    perp=np.array([-(c1-c0)[1],(c1-c0)[0]])/d
    return [p+h*perp,p-h*perp]

def mm_from_conds(conds):
    qs=[]
    for c in conds[:3]:
        if c[0]!='cyc4':return None
        omitted=sorted(set(range(6))-set(V.index(ch) for ch in c[1]))
        qs.append(tuple(omitted))
    return tuple(sorted(qs))

def _normalize_hex(P):
    P=np.array(P,float)
    v=P[1]-P[0];sc=np.linalg.norm(v)
    if sc<0.08:return None
    ca=v[0]/sc;sa=v[1]/sc
    R=np.array([[ca,sa],[-sa,ca]])
    Q=(P-P[0])@R.T/sc
    if abs(Q[1,1])>1e-7:return None
    z=[]
    for i in range(2,6):z.extend(Q[i])
    return np.array(z,float)

def _build_lattice_pool(mm,count=96):
    from scipy.spatial import ConvexHull
    rng=np.random.RandomState(9173+sum((a+1)*17+(b+1)*31 for a,b in mm))
    out=[];tries=0
    while len(out)<count and tries<120000:
        tries+=1
        cs=rng.randn(3,2)*0.8;rs=rng.uniform(1.0,2.0,3)
        ints=[];ok=True
        for i,j in itertools.combinations(range(3),2):
            ii=_circle_intersections(cs[i],rs[i],cs[j],rs[j])
            if ii is None:ok=False;break
            ints.append(ii)
        if not ok:continue
        arr=[];typ=[]
        for k in range(3):
            for b in range(2):arr.append(ints[k][b]);typ.append(k)
        arr=np.array(arr)
        try:h=list(ConvexHull(arr).vertices)
        except Exception:continue
        if len(h)!=6:continue
        for orient in (h,list(reversed(h))):
            for sh in range(6):
                hh=orient[sh:]+orient[:sh]
                pos={}
                for hp,idx in enumerate(hh):pos.setdefault(typ[idx],[]).append(hp)
                if any(len(pos.get(k,[]))!=2 for k in range(3)):continue
                cur=tuple(sorted(tuple(sorted(pos[k])) for k in range(3)))
                if cur!=mm:continue
                z=_normalize_hex(arr[hh])
                if z is not None:
                    out.append(z);break
            if len(out)>=count:break
    return out

def lattice_seeds_torch(batch,mm,rng):
    import torch
    key=tuple(mm)
    if key not in _LATTICE_POOLS:
        _LATTICE_POOLS[key]=_build_lattice_pool(key)
    pool=_LATTICE_POOLS[key]
    if not pool:return None
    zs=[]
    for _ in range(batch):
        z=np.array(pool[rng.randint(len(pool))],float)
        z=z+rng.normal(scale=0.025,size=z.shape)
        zs.append(z)
    dev='cuda' if torch.cuda.is_available() else 'cpu'
    return torch.tensor(np.array(zs),dtype=torch.float32,device=dev)

def solve_free_diverse(conds,n,seed=0,batch=640,need=5):
    """Generic free-polygon solver with connector-length and geometric diversity,
    reducing the least-squares attractor toward highly symmetric cyclic configurations."""
    import torch
    rng=np.random.RandomState(seed)
    mm=mm_from_conds(conds)
    z0=lattice_seeds_torch(batch,mm,rng) if mm is not None else None
    if z0 is None:z0=gpu_miner.seeds_torch(batch,n,rng,'cuda' if torch.cuda.is_available() else 'cpu')
    z,mx=gpu_miner.lm_solve(conds,n,z0)
    zz=z.detach().cpu().numpy();good=np.where((mx<2e-7).detach().cpu().numpy())[0]
    zcand=gpu_miner.greedy_diverse([zz[q] for q in good],min(len(good),need*5))
    raw=[]
    from miner3 import convex_hull_order,degenerate
    for zq in zcand:
        P0=gpu_miner.unpack(zq,n)
        if not convex_hull_order(P0,n) or degenerate(P0,n):continue
        if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08:continue
        P=gpu_miner.refine_cpu(P0,conds,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):raw.append(P)
    import itertools
    def collscore(P):
        ls=[np.linalg.norm(P[i]-P[j]) for i,j in itertools.combinations(range(n),2)]
        return min(abs(ls[i]-ls[j])/max(1e-9,ls[i],ls[j]) for i,j in itertools.combinations(range(len(ls)),2))
    raw=sorted(raw,key=collscore,reverse=True)
    out=[]
    for P in raw:
        if not out or min(np.linalg.norm(P.flatten()-Q.flatten()) for Q in out)>0.08:out.append(P)
        if len(out)>=need:break
    return out


def canon_prod3_relation(c):
    if c[0] in ('prod3','vprod3'):
        if c[0]=='prod3':aa=tuple(c[1:4]);bb=tuple(c[4:7])
        else:aa=tuple(c[1]);bb=tuple(c[2])
        aa=tuple(sorted(aa));bb=tuple(sorted(bb))
        return ('prod3',)+tuple(sorted([aa,bb]))
    return None

LATTICE_UNIVERSAL_PROD3={
 ((0,3),(1,4),(2,5)):[
  (('AB','CD','EF'),('AF','BC','DE')),
  (('AB','CE','DF'),('AC','BF','DE')),
  (('AC','BD','EF'),('AE','BC','DF')),
  (('AE','BF','CD'),('AF','BD','CE'))],
 ((0,1),(2,5),(3,4)):[
  (('AC','BD','EF'),('AE','BF','CD')),
  (('AC','BE','DF'),('AD','BF','CE')),
  (('AD','BC','EF'),('AF','BE','CD')),
  (('AE','BC','DF'),('AF','BD','CE'))],
 ((0,3),(1,2),(4,5)):[
  (('AB','CE','DF'),('AE','BF','CD')),
  (('AB','CF','DE'),('AF','BE','CD')),
  (('AC','BE','DF'),('AE','BD','CF')),
  (('AC','BF','DE'),('AF','BD','CE'))],
 ((0,5),(1,4),(2,3)):[
  (('AB','CE','DF'),('AC','BD','EF')),
  (('AB','CF','DE'),('AD','BC','EF')),
  (('AC','BF','DE'),('AE','BC','DF')),
  (('AD','BF','CE'),('AE','BD','CF'))],
}
def lattice_mm_for_qs(q1,q2,q3):
    pairs=[]
    for q in (q1,q2,q3):
        pairs.append(tuple(sorted(set(range(6))-set(V.index(ch) for ch in q))))
    return tuple(sorted(pairs))
def lattice_universal_relation(c,mm):
    cc=canon_prod3_relation(c)
    if cc is None:return False
    uni={canon_prod3_relation(('vprod3',a,b)) for a,b in LATTICE_UNIVERSAL_PROD3.get(mm,[])}
    return cc in uni


def lattice_radical_center_trivial(inputconds,th,qs,n=6):
    """Algebraic radical-center filter for three-circle lattices.

    The pairwise common chords of the three circles concur at the radical centre P.
    Add symbolic log-length variables PV, the power row and the four standard
    intersecting-secant similarity rows for each circle, then test whether the
    proposed target lies in the rational span of those universal rows plus the
    proposed metric input(s). This subsumes cruder prod3-only lattice filters.
    """
    if th[0] not in ('veq','vprod','vprod3'):return False
    if len(qs)!=3:return False
    VV=VALL[:n]
    segs=[''.join(x) for x in itertools.combinations(VV,2)]
    pvars=['P'+v for v in VV]
    ix={s:i for i,s in enumerate(segs+pvars)}
    def cs(a,b):return ''.join(sorted(a+b))
    def vec(terms):
        v=np.zeros(len(ix))
        for s,e in terms:
            if s in ix:v[ix[s]]+=e
        return v
    def metric_vec(c):
        if c[0]=='eq':return vec([(cs(*c[1]),1),(cs(*c[2]),-1)])
        if c[0]=='prod':return vec([(cs(*c[1]),1),(cs(*c[2]),1),(cs(*c[3]),-1),(cs(*c[4]),-1)])
        if c[0]=='prod3':return vec([(cs(*c[1]),1),(cs(*c[2]),1),(cs(*c[3]),1),(cs(*c[4]),-1),(cs(*c[5]),-1),(cs(*c[6]),-1)])
        return None
    def hit_vec(c):
        if c[0]=='veq':return vec([(cs(*c[1]),1),(cs(*c[2]),-1)])
        if c[0]=='vprod':return vec([(cs(*c[1][0]),1),(cs(*c[1][1]),1),(cs(*c[2][0]),-1),(cs(*c[2][1]),-1)])
        if c[0]=='vprod3':return vec([(cs(*c[1][0]),1),(cs(*c[1][1]),1),(cs(*c[1][2]),1),(cs(*c[2][0]),-1),(cs(*c[2][1]),-1),(cs(*c[2][2]),-1)])
        return None
    common=[]
    for i,j in itertools.combinations(range(3),2):
        z=sorted(set(qs[i])&set(qs[j]))
        if len(z)!=2:return False
        common.append((i,j,z))
    rows=[]
    for i in range(3):
        pairs=[]
        for a,b,z in common:
            if a==i:pairs.append(z)
            elif b==i:pairs.append(z)
        if len(pairs)!=2:return False
        u,v=pairs[0];x,y=pairs[1]
        def pv(ch):return 'P'+ch
        # equal power on the two secants uv and xy
        rows.append(vec([(pv(u),1),(pv(v),1),(pv(x),-1),(pv(y),-1)]))
        # triangles Pux and Pyv are similar: Pu/Py = Px/Pv = ux/yv
        ux,xyv=cs(u,x),cs(y,v)
        rows.append(vec([(pv(u),1),(pv(y),-1),(ux,-1),(xyv,1)]))
        rows.append(vec([(pv(x),1),(pv(v),-1),(ux,-1),(xyv,1)]))
        # triangles Puy and Pxv are similar: Pu/Px = Py/Pv = uy/xv
        uy,xv=cs(u,y),cs(x,v)
        rows.append(vec([(pv(u),1),(pv(x),-1),(uy,-1),(xv,1)]))
        rows.append(vec([(pv(y),1),(pv(v),-1),(uy,-1),(xv,1)]))
    tv=hit_vec(th)
    if tv is None or not np.any(tv):return False
    for c in inputconds:
        mv=metric_vec(c)
        if mv is not None:rows.append(mv)
    if not rows:return False
    try:
        R=np.array(rows,dtype=float).T
        return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.column_stack([R,tv]),tol=1e-9)
    except Exception:return False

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
 q1,q2,q3=triples[rng.randint(len(triples))]
 # one additional nonlinear metric coupling besides the backward target
 mbase=targets[rng.randint(len(targets))]
 t=targets[rng.randint(len(targets))]
 if trivially_cancellable_target(mbase) or trivially_cancellable_target(t):continue
 if degenerate_metric_shape(mbase) or degenerate_metric_shape(t):continue
 mmcur=lattice_mm_for_qs(q1,q2,q3)
 if lattice_universal_relation(mbase,mmcur) or lattice_universal_relation(t,mmcur):continue
 # angle/perpendicular targets have repeatedly collapsed to short cyclic chases; prioritize metric couplings
 if mbase[0] in ('ang','perp','area') or t[0] in ('ang','perp','area'):continue
 if canon_eq_input(mbase)==canon_eq_input(t):continue
 key=(q1,q2,q3,canon_eq_input(mbase),canon_eq_input(t))
 if key in seen:continue
 seen.add(key)
 base=[('cyc4',q1),('cyc4',q2),('cyc4',q3),mbase,t]
 try:
  inst=solve_free_diverse(base,6,seed=4000+17*step+wid,batch=768,need=6)
 except Exception as e:continue
 if len(inst)<6:continue
 if numerical_symmetry_branch(inst,6):
  print('bwtri',wid,step,q1,q2,q3,mbase,t,'solutions',len(inst),'symbase',flush=True);continue
 try:common=scan_world(inst[:6],6)
 except Exception:continue
 # discard target itself and relations trivially implied by cyclicity closure
 basequads=gpu_miner.expected_cyclic_closure_gpu({q1,q2,q3})
 _forced=forced_extra_cyclic_quads(inst[:6],basequads,6)
 if _forced:
  print('bwtri',wid,step,q1,q2,q3,mbase,t,'solutions',len(inst),'hidden-cyclicity',_forced[:6],flush=True);continue
 scanconds=[]
 for q in sorted(basequads):
  scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
  for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
 scanconds += base
 # close equal inscribed angles in explicit circles to equal chord lengths, then close
 # those chord equalities back to additional visible inscribed angles
 _ik,_ia,_ie,_it=gpu_miner.input_keys_and_filters(scanconds,6)
 _ce=gpu_miner.cyclic_inscribed_chord_equalities(basequads,_ia,6)
 for _ep in sorted(_ce):scanconds.append(('eq',_ep[0],_ep[1]))
 if _ce:
  _ik,_ia,_ie,_it=gpu_miner.input_keys_and_filters(scanconds,6)
  for _ak in sorted(gpu_miner.cyclic_equal_chord_anglekeys(basequads,_ik,6)):scanconds.append(('ang',_ak[0],_ak[1]))
 _iso=gpu_miner.triangle_isosceles_side_equalities({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'})
 for _ep in sorted(_iso):scanconds.append(('eq',_ep[0],_ep[1]))
 suppseeds=set()
 for q in sorted(basequads):suppseeds |= gpu_miner.cyc_quad_suppkeys_gpu(q)
 anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 _teq=set()
 for _ep in sorted(_teq):scanconds.append(('eq',_ep[0],_ep[1]))
 _zig=set()
 if _zig:
  for _ak in sorted(_zig):scanconds.append(('ang',_ak[0],_ak[1]))
  anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure({tuple(sorted([c[1],c[2]])) for c in scanconds if c[0]=='ang'},suppseeds)
 goods=[]
 for h in sorted(common,key=repr):
  if same_target(h,t):continue
  if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or anglefind(gpu_miner.canonical_angle(h[1]))==anglefind(gpu_miner.canonical_angle(h[2])) or tuple(sorted([gpu_miner.canonical_angle(h[1]),gpu_miner.canonical_angle(h[2])])) in angsuppkeys or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],6)):continue
  if (gpu_miner.additive_product_linear_trivial(scanconds,h,6) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,6) or gpu_miner.lengthsum_linear_trivial(scanconds,h)
   or gpu_miner.multiplicative_trivial(scanconds,h,6) or gpu_miner.additive_product_trivial(scanconds,h,set())
   or gpu_miner.additive_sum_trivial(scanconds,h,set()) or gpu_miner.additive_area_trivial(scanconds,h,6)
   or gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,6)):continue
  if two_center_fan_trivial(scanconds,h):continue
  if gpu_miner.angle_subtraction_trivial(scanconds,h):continue
  if gpu_miner.reflection_symmetry_dimension_trap(base,h,6):continue
  if gpu_miner.directed_angle_chase_trivial(base,basequads,h,6):continue
  ci=as_input(h)
  if ci is None or ci[0]=='para':continue
  if lattice_universal_relation(h,mmcur) or lattice_universal_relation(ci,mmcur):continue
  if gpu_miner.cyclic_ptol_repackaging(ci,basequads,6):continue
  if gpu_miner.sas_product_in_cyclic_quads(ci,basequads,6):continue
  # every vertex materially participates across the three proposed hypotheses
  used=set(q1+q2+q3)
  for x in ci[1:]+mbase[1:]:used.update(str(x))
  if len(used)<6:continue
  goods.append((h,ci))
 if not goods:
  print('bwtri',wid,step,q1,q2,q3,mbase,t,'solutions',len(inst),'barren',flush=True);continue
 print('bwtri',wid,step,q1,q2,q3,mbase,t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 if len(goods)>12:
  from collections import Counter
  print('  explosion',Counter(g[0] for g in goods),'examples',goods[:8],flush=True)
  continue
 tried=set()
 def validate_forward(fwd,desc):
  th=as_hit(t)
  if lattice_universal_relation(t,mmcur):return False
  if gpu_miner.cyclic_ptol_repackaging(t,basequads,6):return False
  if gpu_miner.sas_product_in_cyclic_quads(t,basequads,6):return False
  if gpu_miner.reflection_symmetry_dimension_trap(fwd,th,6):return False
  if gpu_miner.lengthsum_linear_trivial(list(fwd),th):return False
  _input_metrics=[]
  for _c in fwd:
   if _c[0] in ('eq','prod','prod3') and _c!=mbase:_input_metrics.append(_c)
  if lattice_radical_center_trivial(_input_metrics,th,(q1,q2,q3),6):
   print('  radical-center-trivial',desc,'target',t,flush=True);return False
  _alg=list(fwd)
  for _q in sorted(basequads):
   _alg.append(('ptol',_q[0]+_q[1],_q[2]+_q[3],_q[1]+_q[2],_q[0]+_q[3],_q[0]+_q[2],_q[1]+_q[3]))
  for _a,_b in LATTICE_UNIVERSAL_PROD3.get(mmcur,[]):
   _alg.append(('prod3',)+tuple(_a)+tuple(_b))
  if (gpu_miner.multiplicative_trivial(_alg,th,6) or gpu_miner.additive_product_trivial(_alg,th,set())
   or gpu_miner.additive_sum_trivial(_alg,th,set()) or gpu_miner.additive_area_trivial(_alg,th,6)):return False
  _aug=list(fwd)
  for _ak in sorted(set()):_aug.append(('ang',_ak[0],_ak[1]))
  if gpu_miner.directed_angle_chase_trivial(_aug,basequads,th,6):return False
  key=tuple(map(str,fwd))
  if key in tried:return False
  tried.add(key)
  try:
   fs=solve_free_diverse(fwd,6,seed=7000+step,batch=768,need=4)
  except Exception:return False
  if len(fs)<4:return False
  res=[eval_target(P,t) for P in fs]
  if max(map(abs,res))>=2e-7:
   print('  bwtrireject',desc,'res',round(max(map(abs,res)),4),flush=True);return False
  if numerical_symmetry_branch(fs,6):
   print('  bwtrisym',desc,'target',t,flush=True);return False
  # Brianchon-only necessity screen: replace the metric incircle by bare concurrence

  if not (isinstance(desc,tuple) and desc and desc[0]=='pair'):
   try:
    amb=solve_free_diverse(fwd[:-1],6,seed=9800+step,batch=640,need=5)
    if len(amb)>=4 and gpu_miner.ambient_ratio_repackaging(amb,fwd[-1],th):
     print('  ambientrepackage',desc,'target',t,flush=True);return False
   except Exception:pass
  decoy=False;relaxinfo=[]
  for kk in range(len(fwd)):
   sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
   for sd in range(2):
    try:zz=solve_free_diverse(sub,6,seed=9100+37*sd+step,batch=512,need=2)
    except Exception:continue
    vals += [eval_target(P,t) for P in zz]
   relaxinfo.append((kk,vals))
   if vals and max(map(abs,vals))<2e-7:decoy=True;break
  if decoy:
   print('  bwtridecoy',desc,'target',t,'hyp',kk,flush=True);return False
  rec={'base':base,'input':desc,'hit':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd}
  out.append(rec);pickle.dump(out,open('bwtri%d_hits.pkl'%wid,'wb'))
  print('  BWTRI-CAND',desc,'target',t,'res',max(map(abs,res)),'n',len(fs),flush=True)
  return True
 # first try single backward relations; pairs involving an already sufficient single are redundant
 singlesuccess=set()
 for h,ci in goods[:4]:
  if validate_forward([('cyc4',q1),('cyc4',q2),('cyc4',q3),mbase,ci],ci):singlesuccess.add(canon_eq_input(ci))
 # then try pairs: two independent backward observations can jointly pin down the inverse locus
 from itertools import combinations
 for (h1,c1),(h2,c2) in combinations(goods[:5],2):
  if canon_eq_input(c1) in singlesuccess or canon_eq_input(c2) in singlesuccess:continue
  if canon_eq_input(c1)==canon_eq_input(c2):continue
  if c1[0]=='ang' and c2[0]=='ang':
   if gpu_miner.directed_angle_chase_trivial([('cyc4',q1),('cyc4',q2),('cyc4',q3),mbase,c1],basequads,('vang',c2[1],c2[2]),6):continue
  validate_forward([('cyc4',q1),('cyc4',q2),('cyc4',q3),mbase,c1,c2],('pair',c1,c2))
