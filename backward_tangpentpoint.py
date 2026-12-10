"""Backward invention in tangential pentagons with X defined as a connector-line intersection.
No explicit circumcircle or spiral/perpendicularity machinery is imposed."""
import sys,pickle
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import gpu_miner
from gpu_miner import VALL
from tangpoint_miner import solve_tangpoint,xpoint_np
from poly_triager import target_res

wid=int(sys.argv[1]) if len(sys.argv)>1 else 0
rng=np.random.RandomState(1881+wid)
V=VALL[:5];n=5

def solve_tp(conds,n,seed=0,batch=640,need=5):
    Ps=solve_tangpoint(conds,n,seed=seed,batch=batch,need=need)
    out=[]
    for P in Ps:
        M=xpoint_np(P,conds,n)
        if M is not None:out.append((P,M))
    return out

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
 # auxiliary-point cyclicity scan: X with any three polygon vertices.
 import itertools as _it
 for tri in _it.combinations(VALL[:n],3):
  q='X'+''.join(tri)
  vals=[];sc=1e-30
  for P,M in inst:
   def lp(ch):return M if ch=='X' else P[VALL[:n].index(ch)]
   pts=[lp(ch) for ch in q]
   rows=[]
   for xx,yy in pts:rows.append([xx,yy,xx*xx+yy*yy,1.0])
   vals.append(float(np.linalg.det(np.array(rows))))
   sc=max(sc,max(np.linalg.norm(pts[i]-pts[j]) for i in range(4) for j in range(i+1,4))**4)
  if max(abs(x) for x in vals)/sc<2e-7:xrels.add(('cyc4',q))
 return base|xrels
def product_cancellation_isosceles(fs,baseprod,target):
    """Reject a target differing from another product hypothesis by one factor
    when the differing factors are forced equal on every forward solution."""
    if not (isinstance(baseprod,tuple) and isinstance(target,tuple) and baseprod[0]=='prod' and target[0]=='prod'):return False
    def mons(c):return [frozenset([canon_seg(c[1]),canon_seg(c[2])]),frozenset([canon_seg(c[3]),canon_seg(c[4])])]
    mb=mons(baseprod);tt=mons(target)
    for aa,bb in [(tt,mb),(mb,tt)]:
        for i in range(2):
            for j in range(2):
                if aa[i]!=bb[j]:continue
                ra=aa[1-i];rb=bb[1-j]
                if len(ra&rb)!=1:continue
                da=list(ra-rb);db=list(rb-ra)
                if len(da)!=1 or len(db)!=1:continue
                s1,s2=da[0],db[0];vals=[]
                for P,M in fs:
                    def lp(ch):return M if ch=='X' else P[V.index(ch)]
                    def ln(ss):return float(np.linalg.norm(lp(ss[0])-lp(ss[1])))
                    vals.append(abs(ln(s1)-ln(s2))/max(1e-9,ln(s1),ln(s2)))
                if vals and max(vals)<1e-8:return (s1,s2)
    return False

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
 if h[0]=='cyc4' and 'X' in h[1]:return h
 if h[0]=='vconcyc4':return ('cyc4',h[1])
 return None
def eval_target(P,t,M=None):
    if t[0].startswith('x') and M is not None:
        def lp(ch):return M if ch=='X' else P[VALL[:5].index(ch)]
        def ln(ss):return float(np.linalg.norm(lp(ss[0])-lp(ss[1])))
        if t[0]=='xeq':return ln(t[1])-ln(t[2])
        if t[0]=='xprod':return ln(t[1])*ln(t[2])-ln(t[3])*ln(t[4])
        if t[0]=='xsum':return ln(t[1])+ln(t[2])-ln(t[3])-ln(t[4])
        if t[0]=='xptol':return ln(t[1])*ln(t[2])+ln(t[3])*ln(t[4])-ln(t[5])*ln(t[6])
    if t[0]=='cyc4' and 'X' in t[1] and M is not None:
        def lp(ch):return M if ch=='X' else P[VALL[:5].index(ch)]
        rows=[]
        for ch in t[1]:
            xx,yy=lp(ch);rows.append([xx,yy,xx*xx+yy*yy,1.0])
        return float(np.linalg.det(np.array(rows)))
    return float(target_res(P,as_hit(t)))

def canon_seg(s):
    if 'X' in s:return 'X'+''.join(sorted(s.replace('X','')))
    return ''.join(sorted(s))
def _cycquad(c):
    if c[0]=='cyc4':return set(c[1])
    if c[0]=='vconcyc4':return set(c[1])
    return None

def endpoints_cyclic(conds,l1,l2):
    ep=set(l1+l2)
    return any((q:=_cycquad(c)) is not None and q==ep for c in conds)

def circle_overlap_trivial(conds,target):
    """Union-find cyclic quadruples sharing three vertices: such quads are the same circle.
    Reject a cyclicity target lying inside one resulting concyclic component."""
    tq=_cycquad(target)
    if tq is None:return False
    quads=[]
    for c in conds:
        q=_cycquad(c)
        if q is not None:quads.append(q)
    parent=list(range(len(quads)))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[b]=a
    for i in range(len(quads)):
        for j in range(i+1,len(quads)):
            if len(quads[i]&quads[j])>=3:union(i,j)
    comps={}
    for i,q in enumerate(quads):comps.setdefault(find(i),set()).update(q)
    return any(tq<=u for u in comps.values())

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


def xseg(s):return canon_seg(s)
def x_multiplicative_trivial(conds,hit,pat):
    """Rational exponent-span algebra for vertex/X length equalities and products,
    including the universal intersecting-chords relation of the construction."""
    if hit[0] not in ('xeq','xprod','veq','vprod'):return False
    xs=segs+['X'+v for v in V];ix={s:i for i,s in enumerate(xs)}
    def vec(terms):
        v=[0]*len(xs)
        for s,e in terms:
            ss=xseg(s)
            if ss in ix:v[ix[ss]]+=e
        return v
    rels=[]
    def addprod(a,b,c,d):rels.append(vec([(a,1),(b,1),(c,-1),(d,-1)]))
    for c in conds:
        if c[0] in ('eq','xeq'):rels.append(vec([(c[1],1),(c[2],-1)]))
        elif c[0] in ('prod','xprod'):addprod(c[1],c[2],c[3],c[4])
        elif c[0]=='prod3':rels.append(vec([(c[1],1),(c[2],1),(c[3],1),(c[4],-1),(c[5],-1),(c[6],-1)]))
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)==2:
        l1,l2=lines
        # all universal cyclic-intersection similarity/power products, not just power
        if endpoints_cyclic(conds,l1,l2):
         for key in UNIVX.get((l1,l2),set()):
            (a,b),(c,d)=key;addprod(a,b,c,d)
    if hit[0] in ('xeq','veq'):tv=vec([(hit[1],1),(hit[2],-1)])
    elif hit[0]=='xprod':tv=vec([(hit[1],1),(hit[2],1),(hit[3],-1),(hit[4],-1)])
    else:tv=vec([(hit[1][0],1),(hit[1][1],1),(hit[2][0],-1),(hit[2][1],-1)])
    if not any(tv):return True
    try:
        R=np.array(rels,dtype=float).T
        aug=np.column_stack([R,np.array(tv,dtype=float)])
        return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(aug,tol=1e-9)
    except Exception:return False

def construction_pitot_sums(pat):
    """Opposite side lines of a tangential hexagon make two tangential quadrilaterals.
    Their Pitot equalities are universal construction-line consequences."""
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)!=2:return []
    idx={v:i for i,v in enumerate(V)}
    try:
        q=[]
        for L in lines:
            a,b=idx[L[0]],idx[L[1]]
            if b==(a+1)%6:q.append((a,b))
            elif a==(b+1)%6:q.append((b,a))
            else:return []
    except Exception:return []
    if (q[1][0]-q[0][0])%6==3:q=[q[0],q[1]]
    elif (q[0][0]-q[1][0])%6==3:q=[q[1],q[0]]
    else:return []
    out=[]
    for (i,j),(k,l) in [tuple(q)]:
        if not (j==(i+1)%6 and l==(k+1)%6 and k==(i+3)%6):return []
        # first chain X,V(i+1),V(i+2),V(i+3)
        a,b,c,d=(i+1)%6,(i+2)%6,(i+3)%6,(i+4)%6
        out.append(('X'+V[a],V[b]+V[c],V[a]+V[b],'X'+V[c]))
        # other chain X,V(i+4),V(i+5),V(i)
        e,f=(i+5)%6,i
        out.append(('X'+V[d],V[e]+V[f],V[d]+V[e],'X'+V[f]))
    return out

def construction_pitot_sidechains(pat):
    return []
    """Disabled pending pentagon-specific ex-Pitot indexing. Ordered side chains of the two quadrilaterals cut out by opposite side lines.
    Each result is (s1,s2,s3,s4) in boundary order. Depending on whether the incircle
    is internally or externally tangent in that region, any one of the three pairings
    can be the correct signed Pitot/ex-Pitot relation."""
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)!=2:return []
    idx={v:i for i,v in enumerate(V)}
    try:
        q=[]
        for L in lines:
            a,b=idx[L[0]],idx[L[1]]
            if b==(a+1)%6:q.append((a,b))
            elif a==(b+1)%6:q.append((b,a))
            else:return []
    except Exception:return []
    if (q[1][0]-q[0][0])%6==3:q=[q[0],q[1]]
    elif (q[0][0]-q[1][0])%6==3:q=[q[1],q[0]]
    else:return []
    (i,j),(k,l)=q
    if not (j==(i+1)%6 and l==(k+1)%6 and k==(i+3)%6):return []
    def side(x,y):return ''.join(sorted(x+y))
    a,b,c,d=(i+1)%6,(i+2)%6,(i+3)%6,(i+4)%6
    e,f=(i+5)%6,i
    return [
        ('X'+V[a],side(V[a],V[b]),side(V[b],V[c]),'X'+V[c]),
        ('X'+V[d],side(V[d],V[e]),side(V[e],V[f]),'X'+V[f]),
    ]

def x_lengthsum_trivial(conds,hit,pat=None):
    if hit[0] not in ('xsum','vsum'):return False
    xs=segs+['X'+v for v in V];ix={s:i for i,s in enumerate(xs)}
    def vec(terms):
        v=[0]*len(xs)
        for s,e in terms:
            ss=xseg(s)
            if ss in ix:v[ix[ss]]+=e
        return v
    rows=[]
    for c in conds:
        if c[0] in ('sum','xsum'):rows.append(vec([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)]))
        elif c[0] in ('eq','xeq'):rows.append(vec([(c[1],1),(c[2],-1)]))
    if hit[0]=='xsum':tv=vec([(hit[1],1),(hit[2],1),(hit[3],-1),(hit[4],-1)])
    else:tv=vec([(hit[1][0],1),(hit[1][1],1),(hit[2][0],-1),(hit[2][1],-1)])
    if not any(tv):return False
    def spans(rr):
        if not rr:return False
        try:
            R=np.array(rr,dtype=float).T;aug=np.column_stack([R,np.array(tv,dtype=float)])
            return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(aug,tol=1e-9)
        except Exception:return False
    if spans(rows):return True
    for sides in construction_pitot_sidechains(pat):
        s1,s2,s3,s4=sides
        for (u1,u2),(v1,v2) in [((s1,s3),(s2,s4)),((s1,s2),(s3,s4)),((s1,s4),(s2,s3))]:
            row=vec([(u1,1),(u2,1),(v1,-1),(v2,-1)])
            if spans(rows+[row]):return True
    return False


def _cycset(c):
    if c[0]=='cyc4':return set(c[1])
    if c[0]=='vconcyc4':return set(c[1])
    return None

def connector_triangle_similarity_trivial(pat,inputcond,target,conds):
    """Connector cyclicity often merely completes the second angle of a triangle similarity.
    If two connector lines are UV and WZ and cyclicity hypotheses/targets use the same
    off-line vertex Y, test direct SAS/SSA side ratios and their spiral-partner ratios."""
    if inputcond[0] not in ('prod','xprod') or target[0]!='cyc4':return False
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)!=2:return False
    l1,l2=lines
    L1=set(l1);L2=set(l2)
    tq=_cycset(target)
    if tq is None or 'X' not in tq:return False
    tv=tq-{'X'}
    hyps=[]
    for c in conds:
        q=_cycset(c)
        if q is not None and 'X' in q and q!=tq:hyps.append(q-{'X'})
    def seg(a,b):return ''.join(sorted(a+b))
    def ratio_vectors(pairs):
        out=[]
        for (u1,v1),(u2,v2) in [pairs]:
            for orient in [1,-1]:
                vec={}
                for x,e in [(u1,1),(v1,-1),(u2,-1),(v2,1)]:
                    vec[x]=vec.get(x,0)+orient*e
                out.append(vec)
        return out
    def prodvec(c):
        v={}
        for x,e in [(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)]:v[canon_seg(x)]=v.get(canon_seg(x),0)+e
        return {x:e for x,e in v.items() if e}
    iv=prodvec(inputcond)
    for hq in hyps:
        # Need the same single off-line vertex Y, one endpoint from each connector line
        # in both the hypothesis and target cyclicities.
        yset=hq&tv
        if len(yset)!=1:continue
        Y=next(iter(yset))
        h1=hq&L1-{Y};h2=hq&L2-{Y};t1=tv&L1-{Y};t2=tv&L2-{Y}
        # set difference precedence is confusing in Python; compute explicitly.
        h1={x for x in hq if x in L1 and x!=Y};h2={x for x in hq if x in L2 and x!=Y}
        t1={x for x in tv if x in L1 and x!=Y};t2={x for x in tv if x in L2 and x!=Y}
        if not (len(h1)==len(h2)==len(t1)==len(t2)==1):continue
        hb=next(iter(h1));he=next(iter(h2));ta=next(iter(t1));td=next(iter(t2))
        # Direct triangle correspondence: connector endpoints ta<->td, hb<->he, Y<->Y.
        pairsets=[
            [(seg(ta,hb),seg(td,he)),(seg(ta,Y),seg(td,Y))],
            [(seg(ta,hb),seg(td,he)),(seg(hb,Y),seg(he,Y))],
            [(seg(ta,Y),seg(td,Y)),(seg(hb,Y),seg(he,Y))],
            # Spiral-partner triangles Y,ta,td and Y,hb,he.
            [(seg(Y,ta),seg(Y,hb)),(seg(Y,td),seg(Y,he))],
            [(seg(Y,ta),seg(Y,hb)),(seg(ta,td),seg(hb,he))],
            [(seg(Y,td),seg(Y,he)),(seg(ta,td),seg(hb,he))],
        ]
        for pairs in pairsets:
            for rv in ratio_vectors(pairs):
                rv={x:e for x,e in rv.items() if e}
                if rv==iv or {x:-e for x,e in rv.items()}==iv:return True
    return False


def tangent_length_linear_trivial(pat,inputcond,target,conds,n=5):
    """Linear length-span test after translating sides and connector pieces into
    tangent-length coordinates. Applies when X is the intersection of two polygon
    side lines separated by exactly one side; diagonals remain independent symbols."""
    def islin(c):return c[0] in ('sum','xsum','eq','xeq')
    if not islin(target):return False
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)!=2:return False
    verts=list(VALL[:n])
    def side_index(line):
        for i in range(n):
            if set(line)=={verts[i],verts[(i+1)%n]}:return i
        return None
    ii=side_index(lines[0]);jj=side_index(lines[1])
    if ii is None or jj is None:return False
    # Orient so jj=ii+2 modulo n: the middle side joins the inner endpoints.
    if (jj-ii)%n==2:
        i,j=ii,jj;l1,l2=lines[0],lines[1]
    elif (ii-jj)%n==2:
        i,j=jj,ii;l1,l2=lines[1],lines[0]
    else:return False
    # side i: outer--inner, middle side inner1--inner2, side j: inner--outer
    inner1=verts[(i+1)%n];outer1=verts[i]
    inner2=verts[j%n];outer2=verts[(j+1)%n]
    xmap={}
    for v in verts:xmap[v]='x'+v
    def exprseg(sg):
        sg=canon_seg(sg)
        a,b=sg
        if a=='X' or b=='X':
            v=b if a=='X' else a
            if v==outer1:return {'t':1,xmap[v]:1}
            if v==inner1:return {'t':1,xmap[v]:-1}
            if v==inner2:return {'t':1,xmap[v]:-1}
            if v==outer2:return {'t':1,xmap[v]:1}
            return {'L'+sg:1}
        # Polygon sides are sums of adjacent tangent lengths.
        for k in range(n):
            if {a,b}=={verts[k],verts[(k+1)%n]}:
                return {xmap[a]:1,xmap[b]:1}
        return {'L'+sg:1}
    def vec(c):
        terms=[]
        if c[0] in ('sum','xsum'):
            terms=[(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)]
        elif c[0] in ('eq','xeq'):
            terms=[(c[1],1),(c[2],-1)]
        else:return None
        out={}
        for sg,cf in terms:
            for k,v in exprseg(sg).items():out[k]=out.get(k,0)+cf*v
        return {k:v for k,v in out.items() if v}
    rows=[]
    extra=[inputcond]
    if isinstance(inputcond,tuple) and inputcond and inputcond[0]=='pair':extra=[inputcond[1],inputcond[2]]
    for c in list(conds)+extra:
        if islin(c):
            v=vec(c)
            if v is not None:rows.append(v)
    tv=vec(target)
    if tv is None or not rows:return False
    keys=sorted(set().union(*(set(r) for r in rows),set(tv)))
    import numpy as _np
    M=_np.array([[r.get(k,0.0) for k in keys] for r in rows],float)
    if len(M)==0 or _np.linalg.matrix_rank(M,1e-10)==0:return False
    q=_np.array([tv.get(k,0.0) for k in keys],float)
    return _np.linalg.matrix_rank(M,1e-10)>=_np.linalg.matrix_rank(_np.vstack([M,q]),1e-10)

def canon_eq_input(c):
    if c[0]=='xeq':return ('xeq',tuple(sorted([canon_seg(c[1]),canon_seg(c[2])])))
    if c[0] in ('xprod','xsum'):
        a=tuple(sorted([canon_seg(c[1]),canon_seg(c[2])]));b=tuple(sorted([canon_seg(c[3]),canon_seg(c[4])]))
        return (c[0],tuple(sorted([a,b])))
    if c[0] in ('ang','eq','perp','para','area'):return (c[0],)+tuple(sorted([str(x) for x in c[1:]]))
    if c[0]=='sum':return ('sum',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod':return ('prod',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])))
    if c[0]=='prod3':return ('prod3',tuple(sorted([tuple(sorted(c[1:4])),tuple(sorted(c[4:7]))])))
    if c[0]=='ptol':return ('ptol',tuple(sorted([tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))])),tuple(sorted([c[5],c[6]])))
    if c[0]=='cyc4' and 'X' in c[1]:return ('cyc4','X'+''.join(sorted(c[1].replace('X',''))))
    return tuple(map(str,c))
def same_target(h,t):
 ci=as_input(h)
 return ci is not None and canon_eq_input(ci)==canon_eq_input(t)
def degenerate_metric_shape(c):
    if c[0] in ('ptol','prod3','xptol','xprod3') and len(set(c[1:]))<len(c[1:]):return True
    if c[0] in ('prod','sum','xprod','xsum') and len(set(c[1:]))<4:return True
    return False

def trivially_cancellable_target(t):
 if t[0] in ('sum','prod','xsum','xprod'):return bool({t[1],t[2]}&{t[3],t[4]})
 if t[0]=='prod3':return bool(set(t[1:4])&set(t[4:7]))
 return False

# plain intersection construction: X is the intersection of two vertex connector lines.
# No spiral/perpendicularity coupling is imposed; random nonlinear X-metrics supply the structure.
connectors=[''.join(x) for x in __import__('itertools').combinations(V,2)]
linepairs=[]
for l1,l2 in __import__('itertools').combinations(connectors,2):
    if len(set(l1+l2))==4 and not ({l1,l2}<= {"AD","BE","CF"}):linepairs.append((l1,l2))
patterns=[(('pcon',l1),('pcon',l2)) for l1,l2 in linepairs]
# metric/nonlinear vertex target catalog
segs=[''.join(x) for x in __import__('itertools').combinations(V,2)]
pairkeys=[tuple(sorted(x)) for x in __import__('itertools').combinations(segs,2)]
targets=[]
for p1,p2 in __import__('itertools').combinations(pairkeys,2):
 if len(set(''.join(p1+p2)))>=5 and not set(p1)&set(p2):targets.append(('prod',p1[0],p1[1],p2[0],p2[1]))
while len([x for x in targets if x[0]=='sum'])<500:
 a,b,c,d=[segs[int(i)] for i in rng.randint(0,len(segs),4)]
 if len(set(a+b+c+d))>=4:targets.append(('sum',a,b,c,d))
while len([x for x in targets if x[0]=='ptol'])<650:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))>=5:targets.append(('ptol',)+tuple(ss))
while len([x for x in targets if x[0]=='prod3'])<450:
 ss=[segs[int(i)] for i in rng.randint(0,len(segs),6)]
 if len(set(''.join(ss)))>=5:targets.append(('prod3',)+tuple(ss))
xsegs=segs+['X'+v for v in V]
def rand_xmetric(rng):
    for _ in range(200):
        ss=list(map(str,rng.permutation(xsegs)[:4]))
        if 'X' not in ''.join(ss):continue
        if len(set(ss))<4:continue
        if set(ss[:2])&set(ss[2:]):continue
        if rng.rand()<0.62:return ('xprod',ss[0],ss[1],ss[2],ss[3])
        return ('xsum',ss[0],ss[1],ss[2],ss[3])
    return None
def rand_xcircle(rng):
    import itertools
    tris=list(itertools.combinations(V,3));tri=tris[rng.randint(len(tris))]
    return ('cyc4','X'+''.join(tri))
def rand_condition(rng):
    if rng.rand()<0.20:return rand_xcircle(rng)
    if rng.rand()<0.48:
        z=rand_xmetric(rng)
        if z is not None:return z
    return targets[rng.randint(len(targets))]
def metric_support(c):
    out=set()
    for x in c[1:]:out.update(str(x).replace('X',''))
    return out
def intersecting_chords_trivial(pat,ci,conds=None):
    if ci[0]!='xprod':return False
    lines=[c[1] for c in pat if c[0]=='pcon']
    if len(lines)!=2:return False
    if conds is not None and not endpoints_cyclic(conds,lines[0],lines[1]):return False
    expected=[]
    for l1,l2 in [lines]:
        pass
    l1,l2=lines
    # intersecting-chords theorem: product of the two X-distances on one line equals
    # the corresponding product on the other line, in either monomial order.
    a=tuple(sorted([canon_seg('X'+l1[0]),canon_seg('X'+l1[1])]))
    b=tuple(sorted([canon_seg('X'+l2[0]),canon_seg('X'+l2[1])]))
    key=tuple(sorted([a,b]))
    ck=canon_eq_input(ci)[1]
    return ck==key

def universal_xproducts_for_lines(l1,l2):
    """Numerically determined universal cyclic-intersection similarity/power products.
    For four concyclic endpoints there are five: intersecting-chords power plus the
    four ratio consequences of the two endpoint-pair triangle similarities."""
    endpoints=sorted(set(l1+l2))
    ss=['X'+v for v in endpoints]+[''.join(x) for x in __import__('itertools').combinations(endpoints,2)]
    mono=[tuple(sorted(x)) for x in __import__('itertools').combinations_with_replacement(ss,2)]
    vals=[]
    rr=np.random.RandomState(4242)
    for z in range(5):
        gaps=rr.dirichlet(np.ones(6))*2*np.pi;th=np.r_[0,np.cumsum(gaps)[:-1]];P=np.c_[np.cos(th),np.sin(th)]
        ii={v:i for i,v in enumerate(V)}
        def pt(ch):return P[ii[ch]]
        a,b=pt(l1[0]),pt(l1[1]);c,d=pt(l2[0]),pt(l2[1])
        M=np.column_stack([b-a,d-c]);tt=np.linalg.solve(M,c-a)[0];X=a+tt*(b-a)
        def lp(ch):return X if ch=='X' else pt(ch)
        def ln(sg):return float(np.linalg.norm(lp(sg[0])-lp(sg[1])))
        vals.append({sg:ln(sg) for sg in ss})
    out=set()
    def key4(a,b,c,d):
        p=tuple(sorted([canon_seg(a),canon_seg(b)]));q=tuple(sorted([canon_seg(c),canon_seg(d)]))
        return tuple(sorted([p,q]))
    for i,(a,b) in enumerate(mono):
        for c,d in mono[i+1:]:
            if len({a,b,c,d})<4 or 'X' not in a+b+c+d:continue
            rratio=[tb[a]*tb[b]/max(1e-9,tb[c]*tb[d]) for tb in vals]
            if max(abs(x-1) for x in rratio)<1e-8:out.add(key4(a,b,c,d))
    return out
UNIVX={}

def xproduct_one_factor_substitution(pat,ci,conds=None):
    """If an xprod differs from a universal intersection similarity/power identity
    in only one of its four length factors, cancellation reduces it immediately to
    an equality of the two differing lengths."""
    if ci[0]!='xprod':return False
    lines=tuple(c[1] for c in pat if c[0]=='pcon')
    if len(lines)!=2:return False
    ck=canon_eq_input(ci)[1]
    def factors(key):
        out=[]
        for mono in key:out += list(mono)
        return sorted(out)
    cf=factors(ck)
    for uk in UNIVX.get(lines,set()):
        uf=factors(uk)
        rem=[]
        for x in cf:
            if x in rem:rem.remove(x)
        # direct multiset intersection size
        inter=0;uu=uf[:]
        for x in cf:
            if x in uu:uu.remove(x);inter+=1
        if inter==3:return True
    return False


def xline_overlap_condition(pat,ci):
    """Reject metric conditions mixing a construction chord UV with its own XU/XV pieces.
    Since U,X,V are collinear by construction, such mixtures usually encode only a
    trivial incidence substitution rather than a genuinely coupled polygon constraint."""
    lines=tuple(c[1] for c in pat if c[0]=='pcon')
    used=set()
    for x in ci[1:]:
        if isinstance(x,str) and len(x)==2:used.add(canon_seg(x))
    for uv in lines:
        uv=canon_seg(uv)
        if uv in used and (canon_seg('X'+uv[0]) in used or canon_seg('X'+uv[1]) in used):return True
    return False

def universal_intersection_xproduct(pat,ci,conds=None):
    if ci[0]!='xprod':return False
    lines=tuple(c[1] for c in pat if c[0]=='pcon')
    if len(lines)!=2:return False
    if conds is not None and not endpoints_cyclic(conds,lines[0],lines[1]):return False
    ck=canon_eq_input(ci)[1]
    return ck in UNIVX.get(lines,set())

def shared_three_factor_xproduct(a,b):
    if a[0]!='xprod' or b[0]!='xprod':return False
    inter=0;bb=list(b[1:])
    for x in a[1:]:
        if x in bb:bb.remove(x);inter+=1
    return inter==3

def analytic_univx(l1,l2):
    a,b=l1;c,d=l2
    def key4(p,q,r,s):
        x=tuple(sorted([canon_seg(p),canon_seg(q)]));y=tuple(sorted([canon_seg(r),canon_seg(s)]))
        return tuple(sorted([x,y]))
    return {
        key4('X'+a,'X'+b,'X'+c,'X'+d),
        key4('X'+a,b+d,'X'+d,a+c),
        key4('X'+c,b+d,'X'+b,a+c),
        key4('X'+a,b+c,'X'+c,a+d),
        key4('X'+d,b+c,'X'+b,a+d),
    }
for _l1,_l2 in linepairs:
    UNIVX[((_l1,_l2))]=analytic_univx(_l1,_l2)

print('bwtpent start',wid,'patterns',len(patterns),'targets',len(targets),flush=True)
allquads=set()
out=[];seen=set()
for step in range(100000):
 pat=patterns[rng.randint(len(patterns))]
 mbase=rand_condition(rng);t=rand_condition(rng)
 if mbase is None or t is None:continue
 if trivially_cancellable_target(mbase) or trivially_cancellable_target(t):continue
 if degenerate_metric_shape(mbase) or degenerate_metric_shape(t):continue
 if canon_eq_input(mbase)==canon_eq_input(t):continue
 if shared_three_factor_xproduct(mbase,t):continue
 if universal_intersection_xproduct(pat,mbase) or universal_intersection_xproduct(pat,t):continue
 if xproduct_one_factor_substitution(pat,mbase) or xproduct_one_factor_substitution(pat,t):continue
 if xline_overlap_condition(pat,mbase) or xline_overlap_condition(pat,t):continue
 key=(pat,canon_eq_input(mbase),canon_eq_input(t))
 if key in seen:continue
 seen.add(key)
 base=list(pat)+[mbase,t]
 try:inst=solve_tp(base,5,seed=3000+17*step+wid,batch=512,need=6)
 except Exception:continue
 if len(inst)<6:continue
 if numerical_symmetry_branch(inst,5):
  print('bwtpent',wid,step,len(pat),t,'solutions',len(inst),'symbase',flush=True);continue
 try:common=scan_world(inst[:5],5)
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
  if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or anglefind(gpu_miner.canonical_angle(h[1]))==anglefind(gpu_miner.canonical_angle(h[2])) or tuple(sorted([gpu_miner.canonical_angle(h[1]),gpu_miner.canonical_angle(h[2])])) in angsuppkeys or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],5)):continue
  if not h[0].startswith('x') and (gpu_miner.additive_product_linear_trivial(scanconds,h,5) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,5)
   or gpu_miner.lengthsum_linear_trivial(scanconds,h) or gpu_miner.multiplicative_trivial(scanconds,h,5)
   or gpu_miner.additive_product_trivial(scanconds,h,set()) or gpu_miner.additive_sum_trivial(scanconds,h,set())
   or gpu_miner.additive_area_trivial(scanconds,h,5) or gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,5)):continue
  if gpu_miner.angle_subtraction_trivial(scanconds,h):continue
  if gpu_miner.reflection_symmetry_dimension_trap(scanconds,h,5):continue
  if gpu_miner.directed_angle_chase_trivial(scanconds,allquads,h,5):continue
  ci=as_input(h)
  if ci is None:continue
  if gpu_miner.cyclic_ptol_repackaging(ci,allquads,5):continue
  if not ci[0].startswith('x') and gpu_miner.sas_product_in_cyclic_quads(ci,allquads,5):continue
  if spiral_trivial_xrelation(pat,ci):continue
  if intersecting_chords_trivial(pat,ci,scanconds):continue
  if universal_intersection_xproduct(pat,ci,scanconds):continue
  if xproduct_one_factor_substitution(pat,ci,scanconds):continue
  if xline_overlap_condition(pat,ci):continue
  if connector_triangle_similarity_trivial(pat,ci,t,scanconds):continue
  if tangent_length_linear_trivial(pat,ci,t,scanconds,5):continue
  if x_multiplicative_trivial(scanconds,h,pat) or x_lengthsum_trivial(scanconds,h,pat):continue
  if ci[0]=='ang':continue
  used=set()
  for c in pat:
   used.update(c[1])
   if len(c)>2:used.update(c[2])
  for cc in [mbase,ci]:used |= metric_support(cc)
  if len(used)<5:continue
  goods.append((h,ci))
 if not goods:
  print('bwtpent',wid,step,len(pat),t,'solutions',len(inst),'barren',flush=True);continue
 print('bwtpent',wid,step,len(pat),t,'solutions',len(inst),'rawhits',len(goods),flush=True)
 if len(goods)>12:
  from collections import Counter
  cc=Counter(g[0] for g in goods)
  print('  explosion',cc,'examples',goods[:8],flush=True)
  continue
 tried=set()
 def validate_forward(fwd,desc):
  th=as_hit(t)
  if gpu_miner.cyclic_ptol_repackaging(t,allquads,5):return False
  if not t[0].startswith('x') and gpu_miner.sas_product_in_cyclic_quads(t,allquads,5):return False
  if gpu_miner.reflection_symmetry_dimension_trap([c for c in fwd if c[0]!='spir'],th,5):return False
  fscan=[]
  for q in sorted(allquads):
   fscan.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
   for ak in sorted(gpu_miner.cyc_quad_anglekeys_gpu(q)):fscan.append(('ang',ak[0],ak[1]))
  fscan += [c for c in fwd if c[0]!='spir']
  if gpu_miner.directed_angle_chase_trivial(fscan,allquads,th,5):return False
  if gpu_miner.lengthsum_linear_trivial(list(fscan),th):return False
  if (gpu_miner.multiplicative_trivial(fscan,th,5) or gpu_miner.additive_product_trivial(fscan,th,set())
   or gpu_miner.additive_sum_trivial(fscan,th,set()) or gpu_miner.additive_area_trivial(fscan,th,5)):return False
  if x_multiplicative_trivial(fscan,th,pat) or x_lengthsum_trivial(fscan,th,pat):return False
  if circle_overlap_trivial(fscan,th):return False
  if not (isinstance(desc,tuple) and desc and desc[0]=='pair') and connector_triangle_similarity_trivial(pat,desc,t,fscan):return False
  if tangent_length_linear_trivial(pat,desc,t,fscan,5):return False
  key=tuple(map(str,fwd))
  if key in tried:return False
  tried.add(key)
  try:fs=solve_tp(fwd,5,seed=7000+step,batch=512,need=4)
  except Exception:return False
  if len(fs)<4:return False
  res=[eval_target(P,t,M) for P,M in fs]
  if max(map(abs,res))>=2e-7:
   print('  bwtpentreject',desc,'res',round(max(map(abs,res)),4),flush=True);return False
  if numerical_symmetry_branch(fs,5):
   print('  bwtpentsymbranch',desc,'target',t,flush=True);return False
  _pc=product_cancellation_isosceles(fs,mbase,t)
  if _pc:
   print('  product-cancellation-isosceles',desc,'target',t,'eq',_pc,flush=True);return False
  if not (isinstance(desc,tuple) and desc and desc[0]=='pair'):
   try:
    amb=solve_tp(fwd[:-1],5,seed=9800+step,batch=640,need=5)
    if len(amb)>=4 and gpu_miner.ambient_ratio_repackaging([P for P,M in amb],fwd[-1],th):
     print('  bwtpentambientrepackage',desc,'target',t,flush=True);return False
   except Exception:pass
  decoy=False;relaxinfo=[]
  for kk in range(len(fwd)):
   if fwd[kk][0]=='pcon':continue
   sub=[x for jj,x in enumerate(fwd) if jj!=kk];vals=[]
   for sd in range(2):
    try:zz=solve_tp(sub,5,seed=9100+37*sd+step,batch=448,need=2)
    except Exception:continue
    vals += [eval_target(P,t,M) for P,M in zz]
   relaxinfo.append((kk,vals))
   if vals and max(map(abs,vals))<2e-7:decoy=True;break
  if decoy:
   print('  bwtpentdecoy',desc,'target',t,'hyp',kk,flush=True);return False
  try:
   from freepoint_miner import solve_freepoint
   fr=[]
   for P in solve_freepoint(fwd,5,seed=11700+step,batch=384,need=4):
    M=xpoint_np(P,fwd,5)
    if M is not None:fr.append((P,M))
   if len(fr)>=3:
    frres=[eval_target(P,t,M) for P,M in fr]
    if max(map(abs,frres))<2e-7:
     print('  bwtpentfreekill',desc,'target',t,'res',max(map(abs,frres)),flush=True);return False
  except Exception:pass
  rec={'base':base,'input':desc,'target':t,'res':res,'relax':relaxinfo,'step':step,'fwd':fwd,'pattern':pat}
  out.append(rec);pickle.dump(out,open('bwtpent%d_hits.pkl'%wid,'wb'))
  print('  BWTPENT-CAND',desc,'target',t,'res',max(map(abs,res)),'n',len(fs),'pattern',pat,flush=True)
  return True
 singlesuccess=set()
 for h,ci in goods[:4]:
  if validate_forward(list(pat)+[mbase,ci],ci):singlesuccess.add(canon_eq_input(ci))
 from itertools import combinations
 for (h1,c1),(h2,c2) in combinations(goods[:5],2):
  if canon_eq_input(c1) in singlesuccess or canon_eq_input(c2) in singlesuccess:continue
  if canon_eq_input(c1)==canon_eq_input(c2):continue
  validate_forward(list(pat)+[mbase,c1,c2],('pair',c1,c2))
