"""GPU miner for mixed tangential/cyclic pentagons and hexagons.

The polygon is tangential to a unit incircle and one selected vertex quadruple is cyclic.
This creates genuinely coupled incircle/circumcircle algebra rather than a bicentric polygon."""

import sys,time
import numpy as np
import torch
from itertools import combinations
from scipy.optimize import least_squares
from miner3 import convex_hull_order,degenerate,symmetry_axis,scan3_fast,vertex_relations
import gpu_miner
from gpu_miner import (VALL,canonical_angle,canonical_seg,greedy_diverse,input_keys_and_filters,
                       canon_products,prodkey4,vertex_angle_concyc,vertex_product_relations,
                       isosceles_x_map,object_hit_input_trivial,line_hit_input_trivial,
                       veq_sum_trivial,circumcenter_vertex_coincidences,hit_uses_center_coincidence,sum_difference_collapse,aa_similarity_maps,vprod_similarity_trivial)
from universal_controls import tangential_universal

def tpoints_torch(z,n):
    zero=z.sum()*0.0;one=zero+1.0
    logits=torch.cat([z.new_zeros(1),z])
    weights=torch.softmax(logits,dim=0)
    gaps=weights*(2*np.pi)
    cum=torch.cumsum(gaps,dim=0)
    th=torch.cat([z.new_zeros(1),cum[:-1]])
    pts=[]
    for i in range(n):
        t1=th[(i-1)%n];t2=th[i]
        n1=torch.stack([torch.cos(t1),torch.sin(t1)])
        n2=torch.stack([torch.cos(t2),torch.sin(t2)])
        det=torch.sin(t2-t1).clamp(min=1e-8)
        x=(torch.sin(t2)-torch.sin(t1))/det
        y=(torch.cos(t1)-torch.cos(t2))/det
        pts.append(torch.stack([x,y]))
    return torch.stack(pts)

def make_tresid_torch(conds,n):
    def resid(z):
        P=tpoints_torch(z,n)
        V=VALL[:n]
        def sv(s):return P[V.index(s[0])]-P[V.index(s[1])]
        def acosang(t):
            b=V.index(t[1]);v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        rs=[]
        for c in conds:
            if c[0]=='eq':
                v1=sv(c[1]);v2=sv(c[2]);rs.append((v1*v1).sum()-(v2*v2).sum())
            elif c[0]=='para':
                v1=sv(c[1]);v2=sv(c[2]);rs.append(v1[0]*v2[1]-v1[1]*v2[0])
            elif c[0]=='perp':
                rs.append((sv(c[1])*sv(c[2])).sum())
            elif c[0]=='area':
                def ar(t):
                    a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
            elif c[0]=='areasum':
                def ar(t):
                    a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])+ar(c[2])-ar(c[3])-ar(c[4]))
            elif c[0]=='ang':
                rs.append(acosang(c[1])-acosang(c[2]))
            elif c[0]=='ang2':
                rs.append(torch.sqrt((1+acosang(c[1]))/2+1e-30)-acosang(c[2]))
            elif c[0]=='prod':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])-ln(c[3])*ln(c[4]))
            elif c[0]=='prod3':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
            elif c[0]=='ptol':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
            elif c[0]=='tdiag':
                a=P[V.index(c[1][0])];b=P[V.index(c[1][1])]
                cr=a[0]*b[1]-a[1]*b[0];vv=b-a
                rs.append(torch.abs(cr)/torch.sqrt((vv*vv).sum()+1e-30)-1.0)
            elif c[0]=='sum':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
        return torch.stack(rs)
    return resid

def lm_tsolve(conds,n,z0,iters=24):
    batch,nvar=z0.shape
    fres=make_tresid_torch(conds,n)
    z=z0.detach().clone();lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None]
    jacsingle=torch.func.jacrev(fres)
    for _ in range(iters):
        R=torch.vmap(fres)(z);loss=(R*R).sum(1)
        J=torch.vmap(jacsingle)(z)
        JTJ=torch.einsum('bki,bkj->bij',J,J)+lam[:,None,None]*eye
        rhs=torch.einsum('bki,bk->bi',J,R)
        try:delta=torch.linalg.solve(JTJ,rhs)
        except Exception:delta=torch.linalg.lstsq(JTJ,rhs[:,:,None]).solution[:,:,0]
        zn=z-delta;Rn=torch.vmap(fres)(zn);ln=(Rn*Rn).sum(1)
        acc=(ln<loss)&torch.isfinite(ln)
        z=torch.where(acc[:,None],zn,z);lam=torch.where(acc,lam*0.35,lam*12).clamp(1e-11,1e8)
    R=torch.vmap(fres)(z)
    return z,torch.abs(R).max(1).values

def seeds_tangent(batch,n,rng,device):
    out=[]
    for _ in range(batch):
        out.append(rng.normal(0,0.45,n-1))
    return torch.tensor(np.array(out),dtype=torch.float64,device=device)

def tpoints_np(z,n):
    logits=np.r_[0.0,z]
    weights=np.exp(logits-logits.max());weights=weights/weights.sum()
    gaps=weights*(2*np.pi)
    th=np.r_[0.0,np.cumsum(gaps)[:-1]]
    pts=[]
    for i in range(n):
        n1=np.array([np.cos(th[(i-1)%n]),np.sin(th[(i-1)%n])])
        n2=np.array([np.cos(th[i]),np.sin(th[i])])
        try:pts.append(np.linalg.solve(np.array([n1,n2]),np.ones(2)))
        except Exception:return None
    return np.array(pts)

def cpu_tresid_z(z,conds,n):
    P=tpoints_np(z,n)
    if P is None:return np.ones(len(conds))*100
    return gpu_miner.cpu_resid(P,conds)

def refine_tangent(z0,conds,n):
    try:
        sol=least_squares(lambda z:cpu_tresid_z(z,conds,n),z0,method='trf',max_nfev=400,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        P=tpoints_np(sol.x,n)
        if P is not None and np.abs(cpu_tresid_z(sol.x,conds,n)).max()<1e-10:return P
    except Exception:pass
    return None


def scan_tangent_incenter(P,n,extraobjs=None):
    """Scan relations involving the tangential polygon's incenter I (the unit-circle center).
    This is a genuine geometric object of the tangential configuration, not a coordinate artifact."""
    from miner3 import buildX,coll3,circle3
    V=VALL[:n]
    Xs,_=buildX(P,n)
    I=np.zeros(2)
    objs=list(Xs.items())+list((extraobjs or {}).items())
    out=set()
    segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    def pt(ch):return P[V.index(ch)]
    # I on diagonals/connector lines (sides are impossible for a nondegenerate incircle, but harmless)
    for sg in segs:
        a,b=pt(sg[0]),pt(sg[1])
        if np.linalg.norm(b-a)>0.05 and abs(coll3(a,b,I))<1e-9:
            out.add(('on','I',sg))
    # I paired with constructed objects: perpendicular/parallel connectors and concyclicity
    for nm,x in objs:
        if np.linalg.norm(x-I)<0.03:continue
        u=x-I
        for sg in segs:
            w=pt(sg[1])-pt(sg[0])
            if np.linalg.norm(w)<0.05:continue
            if abs(np.cross(u,w))<1e-9:out.add(('para','I,'+nm,sg))
            elif abs(u@w)<1e-9:out.add(('perp','I,'+nm,sg))
        for i,j in combinations(range(n),2):
            if min(np.linalg.norm(I-P[i]),np.linalg.norm(I-P[j]),np.linalg.norm(x-P[i]),np.linalg.norm(x-P[j]))<0.03:continue
            cc,r=circle3(P[i],P[j],I)
            if cc is None or r<0.03 or r>200:continue
            if abs(np.linalg.norm(x-cc)-r)<1e-9*max(1.0,r):
                out.add(('concyc','I,'+nm,V[i]+V[j]))
    # collinearities of I with pairs of constructed centers/intersections
    for (n1,x1),(n2,x2) in combinations(objs,2):
        if min(np.linalg.norm(x1-I),np.linalg.norm(x2-I),np.linalg.norm(x1-x2))<0.025:continue
        if abs(coll3(I,x1,x2))<1e-9:
            out.add(('coll3','I',n1,n2))
    return out


def mixed_center_trivial(hit,basequads,n):
    """Trivialities caused by circumcenter perpendicular bisectors. Triangle centers inside
    the input cyclic quadruple coincide with its center; centers whose effective equidistant
    vertex sets share a chord lie on that chord's perpendicular bisector."""
    if not basequads:return False
    def eff(nm):
        if not nm.startswith('O') or len(nm)<4:return None
        vs=set(nm[1:])
        ms=[set(q) for q in basequads if len(vs)==3 and vs<set(q)]
        if ms:
            u=set().union(*ms)
            return u
        return vs
    fields=[]
    if len(hit)>1:fields += str(hit[1]).split(',')
    if hit[0]=='coll3':fields += list(hit[1:])
    effs={x:eff(x) for x in fields if eff(x) is not None}
    vals=list(effs.values())
    for a,b in combinations(range(len(vals)),2):
        if vals[a]==vals[b]:return True
    if hit[0]=='coll3':
        es=[eff(x) for x in hit[1:] if eff(x) is not None]
        if len(es)==3:
            common=es[0]&es[1]&es[2]
            if len(common)>=2:return True
    if hit[0] in ('perp','para') and len(hit)>2 and ',' in str(hit[1]):
        n1,n2=str(hit[1]).split(',')[:2]
        e1,e2=eff(n1),eff(n2)
        if e1 is not None and e2 is not None:
            common=e1&e2
            if len(common)>=2 and set(hit[2])<=common:return True
    return False

def circumcenter_connector_direction_trivial(hit,basequads,conds,n):
    """The join of circumcenters of triangles sharing chord UV lies on the perpendicular
    bisector of UV. Thus it is parallel/perpendicular to any input line already known to be
    perpendicular/parallel to UV."""
    if hit[0] not in ('perp','para') or len(hit)<3 or ',' not in str(hit[1]):return False
    n1,n2=str(hit[1]).split(',')[:2]
    def eff(nm):
        if not nm.startswith('O') or len(nm)<4:return None
        vs=set(nm[1:])
        ms=[set(q) for q in basequads if len(vs)==3 and vs<set(q)]
        if ms:
            u=set().union(*ms)
            return u
        return vs
    e1,e2=eff(n1),eff(n2)
    if e1 is None or e2 is None:return False
    common=e1&e2
    if len(common)<2:return False
    uv=canonical_seg(*sorted(common)[:2])
    seg=canonical_seg(*hit[2])
    for c in conds:
        if hit[0]=='para' and c[0]=='perp' and {canonical_seg(*c[1]),canonical_seg(*c[2])}=={uv,seg}:return True
        if hit[0]=='perp' and c[0]=='para' and {canonical_seg(*c[1]),canonical_seg(*c[2])}=={uv,seg}:return True
    return False

def touchpoint_dict(P,n):
    """Side touchpoints of the unit-incircle tangential polygon, as feet from I=(0,0)."""
    V=VALL[:n];out={}
    for i in range(n):
        a=P[i];b=P[(i+1)%n];ab=b-a;den=ab@ab
        if den>1e-12:out['t'+V[i]+V[(i+1)%n]]=a-ab*((a@ab)/den)
    return out

def scan_tangent_touchpoints(P,n):
    """Scan a deliberately narrow contact-chord grammar: connectors of pairs of side
    touchpoints against polygon chords, their collinearities with vertices, and mixed
    touchpoint/vertex concyclicity."""
    from miner3 import coll3,circle3
    V=VALL[:n];T=touchpoint_dict(P,n);out=set()
    names=list(T)
    segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    def pt(ch):return P[V.index(ch)]
    parent={nm:{nm[1],nm[2]} for nm in names}
    for n1,n2 in combinations(names,2):
        x1,x2=T[n1],T[n2]
        if np.linalg.norm(x2-x1)<0.025:continue
        u=x2-x1
        for sg in segs:
            # connectors lying in a parent side are coordinate tautologies; otherwise scan all chords
            if set(sg)<=parent[n1] or set(sg)<=parent[n2]:continue
            w=pt(sg[1])-pt(sg[0])
            if np.linalg.norm(w)<0.04:continue
            if abs(np.cross(u,w))<1e-9:out.add(('para',n1+','+n2,sg))
            elif abs(u@w)<1e-9:out.add(('perp',n1+','+n2,sg))
        for v in V:
            if v in parent[n1] or v in parent[n2]:continue
            if abs(coll3(x1,x2,pt(v)))<1e-9:out.add(('tcoll',n1+','+n2,v))
        for i,j in combinations(range(n),2):
            # mixed circle through two touchpoints and two polygon vertices
            if min(np.linalg.norm(x1-P[i]),np.linalg.norm(x1-P[j]),np.linalg.norm(x2-P[i]),np.linalg.norm(x2-P[j]))<0.025:continue
            cc,r=circle3(x1,x2,P[i])
            if cc is None or r<0.03 or r>200:continue
            if abs(np.linalg.norm(P[j]-cc)-r)<1e-9*max(1.0,r):
                out.add(('tconcyc',n1+','+n2,V[i]+V[j]))
    return out

_TOUCHUNIV={}
def random_tangential_universal_touch(n,seed=991,count=5):
    if n in _TOUCHUNIV:return _TOUCHUNIV[n]
    rng=np.random.RandomState(seed+n);worlds=[]
    tries=0
    while len(worlds)<count and tries<100:
        tries+=1
        z=rng.normal(0,0.8,n-1)
        P=tpoints_np(z,n)
        if P is None or not convex_hull_order(P,n) or degenerate(P,n):continue
        worlds.append(scan_tangent_touchpoints(P,n))
    ans=set.intersection(*worlds) if worlds else set()
    _TOUCHUNIV[n]=ans
    return ans


def scan_mixed_incenter(P,n,conds):
    from miner3 import circle3
    extra={}
    for c in conds:
        if c[0]!='cyc4':continue
        q=c[1];V=VALL[:n]
        try:
            cc,r=circle3(P[V.index(q[0])],P[V.index(q[1])],P[V.index(q[2])])
            if cc is not None and np.isfinite(cc).all():extra['O'+q]=cc
        except Exception:pass
    return scan_tangent_incenter(P,n,extra)


def random_tangential_universal_i(n,seed=447,count=5):
    """Hits involving I that already hold on unconstrained random tangential polygons are
    classical/universal tangential-structure theorems, not conditional candidates."""
    rng=np.random.RandomState(seed+n*31)
    worlds=[]
    tries=0
    while len(worlds)<count and tries<100:
        tries+=1
        z=rng.normal(0,0.65,n-1)
        P=tpoints_np(z,n)
        if P is not None and convex_hull_order(P,n) and not degenerate(P,n):
            worlds.append(scan_tangent_incenter(P,n))
    if len(worlds)<count:return set()
    return set.intersection(*worlds)


def cyclic_opposite_res(P,quad):
    V=VALL[:n] if False else None
    # helper unused; torch/numpy implementations below inline vertex lookup
    return 0.0

def cyc_quad_anglekeys(quad):
    """Unoriented same-chord angle equalities in a cyclically ordered quadruple.
    Only side chords force equality; diagonal-chord angles are supplementary in convex position."""
    q=list(quad);out=set()
    for i in range(4):
        a,b=q[i],q[(i+1)%4]
        oth=[x for x in q if x not in (a,b)]
        aa=canonical_angle(a+oth[0]+b);bb=canonical_angle(a+oth[1]+b)
        if aa!=bb:out.add(tuple(sorted([aa,bb])))
    return out

def augment_cyc_filters(conds,inputkeys,inputanglekeys,eqclasses,trivialquads):
    inputkeys=set(inputkeys);inputanglekeys=set(inputanglekeys);trivialquads=set(trivialquads)
    qs=[]
    for c in conds:
        if c[0]=='cyc4':
            qname=''.join(sorted(c[1]));trivialquads.add(qname)
            inputanglekeys |= cyc_quad_anglekeys(c[1]);qs.append(set(c[1]))
    # If input quadruples share three vertices they intentionally describe the same circle;
    # close over all four-subsets of their union so five-concyclic lanes do not emit
    # textbook same-circle angle artifacts as discoveries.
    comp=[]
    for q in qs:
        hit=[i for i,u in enumerate(comp) if len(q&u)>=3]
        if not hit:comp.append(set(q))
        else:
            u=set(q)
            for i in reversed(hit):u |= comp.pop(i)
            comp.append(u)
    n=len(VALL) if False else 6
    # infer n from available vertices in conditions; labels are hull ordered
    allv=sorted(set().union(*comp)) if comp else []
    alphabet=VALL[:max(6,len(allv))]
    order={v:i for i,v in enumerate(VALL)}
    for u in comp:
        if len(u)<=4:continue
        for sub in combinations(sorted(u,key=lambda z:order.get(z,99)),4):
            q=''.join(sub);trivialquads.add(''.join(sorted(q)))
            inputanglekeys |= cyc_quad_anglekeys(q)
    return inputkeys,inputanglekeys,eqclasses,trivialquads

def brianchon_opposite_quad(quad,n):
    """Endpoint set of two main diagonals of a tangential hexagon. If cyclic, Brianchon
    gives an immediate equal-power/radical-axis collapse."""
    if n!=6:return False
    return ''.join(sorted(quad)) in {'ABDE','ACDF','BCEF'}


def rand_mixed_conds(rng,n,k):
    if k<1 or (k==2):return None
    V=VALL[:n]
    for _ in range(250):
        ids=sorted(rng.choice(len(V),size=4,replace=False).tolist())
        quad=''.join(V[int(i)] for i in ids)
        if brianchon_opposite_quad(quad,n):continue
        if k==1:return [('cyc4',quad)]
        extra=gpu_miner.rand_gpu_conds(rng,n,k-1)
        if extra is None:continue
        if any(c[0]=='para' for c in extra):continue
        # mixed circle coupling is already strong; avoid multiple rigid length equalities
        if sum(c[0]=='eq' for c in extra)>1:continue
        conds=[('cyc4',quad)]+list(extra)
        usedv=set(quad)
        for c in extra:
            for x in c[1:]:
                if isinstance(x,str):usedv.update(x)
        if len(usedv)<n:continue
        if gpu_miner.angle_fan_decoys(conds,n):continue
        return conds
    return None

# Override the tangent residual builders used by lm_tsolve/refine_tangent in this module.
_orig_make_tresid_torch=make_tresid_torch

def make_tresid_torch(conds,n):
    base=[c for c in conds if c[0]!='cyc4']
    basef=_orig_make_tresid_torch(base,n) if base else None
    def resid(z):
        P=tpoints_torch(z,n);V=VALL[:n]
        def acosang(t):
            b=V.index(t[1]);v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
            return (v1@v2)/torch.sqrt((v1@v1)*(v2@v2)+1e-30)
        rs=[]
        if basef is not None:rs.append(basef(z))
        for c in conds:
            if c[0]=='cyc4':
                q=c[1]
                # opposite angles supplementary in hull-order cyclic quadruple q0,q1,q2,q3
                rs.append((acosang(q[0]+q[1]+q[2])+acosang(q[2]+q[3]+q[0])).reshape(1))
        return torch.cat(rs) if rs else torch.zeros(0,dtype=z.dtype,device=z.device)
    return resid

_orig_cpu_tresid_z=cpu_tresid_z

def cpu_tresid_z(z,conds,n):
    P=tpoints_np(z,n)
    if P is None:return np.ones(len(conds))*100
    base=[c for c in conds if c[0] not in ('cyc4','tdiag')]
    rr=list(gpu_miner.cpu_resid(P,base)) if base else []
    V=VALL[:n]
    for c in conds:
        if c[0]=='tdiag':
            a=P[V.index(c[1][0])];b=P[V.index(c[1][1])]
            cr=a[0]*b[1]-a[1]*b[0];vv=b-a
            rr.append(abs(cr)/np.sqrt((vv@vv)+1e-30)-1.0)
    def acosang(t):
        b=V.index(t[1]);v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
        return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))
    for c in conds:
        if c[0]=='cyc4':
            q=c[1];rr.append(acosang(q[0]+q[1]+q[2])+acosang(q[2]+q[3]+q[0]))
    return np.array(rr)


def expected_cyclic_closure(basequads):
    """Quadruples expected to be cyclic because input quadruples sharing three vertices
    intentionally lie on one common circle (e.g. a five-concyclic-vertex lane)."""
    qs=[set(q) for q in basequads];comp=[]
    for q in qs:
        hit=[]
        for i,u in enumerate(comp):
            if len(q&u)>=3:hit.append(i)
        if not hit:comp.append(set(q))
        else:
            u=set(q)
            for i in reversed(hit):u |= comp.pop(i)
            comp.append(u)
    out=set()
    for u in comp:
        if len(u)>=4:
            for z in combinations(sorted(u),4):out.add(''.join(z))
    # In a tangential hexagon Brianchon makes AD, BE, CF concurrent. If two of the
    # endpoint-pair circles (ABDE, ACDF, BCEF) are present, equal power at that
    # concurrency forces the third endpoint-pair circle as well.
    opp={'ABDE','ACDF','BCEF'}
    present={q for q in basequads if ''.join(sorted(q)) in opp}
    if len(present)>=2:out |= opp
    return out



def brianchon_radical_perp_trivial(hit,conds,n):
    """Brianchon radical-axis perpendicular artifact. If the endpoints of two main
    diagonals are cyclic, their Brianchon intersection has equal power in any two circles
    through those endpoint pairs; when the circles share an endpoint of the third main
    diagonal, that diagonal is their radical axis."""
    if hit[0]!='perp' or ',' not in str(hit[1]) or n!=6:return False
    line=hit[2];mains=['AD','BE','CF']
    if line not in mains:return False
    others=[x for x in mains if x!=line]
    need=''.join(sorted(''.join(others)))
    basequads=expected_cyclic_closure({''.join(sorted(c[1])) for c in conds if c[0]=='cyc4'})
    if need not in basequads:return False
    objs=str(hit[1]).split(',')
    if len(objs)!=2 or any(not x.startswith('O') or len(x)!=4 for x in objs):return False
    sets=[set(x[1:]) for x in objs]
    shared=sets[0]&sets[1]
    lineverts=set(line)
    if len(shared)!=1 or not (shared&lineverts):return False
    ends=[set(x) for x in others]
    for ii in range(2):
        if ends[0]<=sets[ii] and ends[1]<=sets[1-ii]:return True
    return False

def brianchon_angle_transfer(hit,inputanglekeys,n):
    """Tangential-hexagon Brianchon tautology: main diagonal intersections are one point.
    Concyclicity then often restates an input angle equality after replacing X by the third diagonal."""
    if n!=6 or hit[0]!='concyc' or not inputanglekeys:return False
    objs=hit[1].split(',')
    if len(objs)!=2:return False
    bnames={'XADBE','XADCF','XBECF'}
    x1,x2=objs;l1=gpu_miner.parse_xobject(x1);l2=gpu_miner.parse_xobject(x2)
    if l1 is None or l2 is None:return False
    if x1 in bnames:l1=list(l1)+['AD','BE','CF']
    if x2 in bnames:l2=list(l2)+['AD','BE','CF']
    if x1 not in bnames and x2 not in bnames:return False
    seg=hit[2]
    if len(seg)!=2:return False
    u,v=seg[0],seg[1]
    for uu,vv in [(u,v),(v,u)]:
        for i in range(len(l1)):
            for j in range(len(l2)):
                if uu not in l1[i] or uu not in l2[j]:continue
                # choose a possibly different line through the other chord endpoint in each object
                for ii in range(len(l1)):
                    for jj in range(len(l2)):
                        if vv not in l1[ii] or vv not in l2[jj]:continue
                        def other(line,p):return line[0] if line[1]==p else line[1]
                        a1=gpu_miner.canonical_angle(other(l1[i],uu)+uu+other(l2[j],uu))
                        a2=gpu_miner.canonical_angle(other(l1[ii],vv)+vv+other(l2[jj],vv))
                        if tuple(sorted([a1,a2])) in inputanglekeys:return True
    return False

def adjacent_side_eq(conds,n):
    V='ABCDEF'[:n];sides={tuple(sorted((V[i],V[(i+1)%n]))) for i in range(n)}
    for c in conds:
        if c[0]=='eq' and tuple(sorted(c[1])) in sides and tuple(sorted(c[2])) in sides and set(c[1])&set(c[2]):return True
    return False


def tangential_side_angle_trivial(conds,hit,n):
    """In a tangential polygon, equality of two adjacent sides sharing X cancels the X tangent
    length and forces the interior angles at the other endpoints to be equal."""
    if hit[0]!='vang':return False
    centers={hit[1][1],hit[2][1]}
    V='ABCDEF'[:n]
    sides={canonical_seg(V[i],V[(i+1)%n]) for i in range(n)}
    for c in conds:
        if c[0]!='eq':continue
        s1,s2=canonical_seg(*c[1]),canonical_seg(*c[2])
        if s1 not in sides or s2 not in sides:continue
        common=set(s1)&set(s2)
        if len(common)!=1:continue
        ends=(set(s1)|set(s2))-common
        if len(ends)==2 and set(ends)==centers:return True
    return False


def explicit_bisector_lines_mixed(conds,inputanglekeys,n):
    """Vertex-line internal angle bisectors directly forced by input angle equalities."""
    V=VALL[:n];lines=set(gpu_miner.input_internal_bisector_lines(inputanglekeys,n).values())
    def ray_inside(v,a,b,c):
        if len({v,a,b,c})<4 or min(v,a,b,c)<'A' or max(v,a,b,c)>'Z':return False
        if v not in V or a not in V or b not in V or c not in V:return False
        order=[x for x in V if x!=v]
        ia=order.index(a);ib=order.index(b)
        cur=ia;chain=[]
        while cur!=ib:
            chain.append(order[cur]);cur=(cur+1)%len(order)
        chain.append(order[cur])
        return c in chain[1:-1]
    def eqangles(a):
        out={a}
        for x,y in inputanglekeys:
            if x==a:out.add(y)
            if y==a:out.add(x)
        return out
    for c in conds:
        if c[0]!='ang2':continue
        whole,half0=c[1],c[2]
        for half in eqangles(half0):
            if whole[1]!=half[1]:continue
            v=whole[1];ew={whole[0],whole[2]};eh={half[0],half[2]};sh=list(ew&eh)
            if len(sh)!=1:continue
            new=list(eh-ew)
            if len(new)!=1:continue
            a=(ew-{sh[0]}).pop();w=new[0]
            if ray_inside(v,a,sh[0],w) or ray_inside(v,sh[0],a,w):lines.add(canonical_seg(v,w))
    return lines

def tangential_bisector_transfer_keys(conds,inputanglekeys,n):
    """In a tangential polygon the incenter lies on every vertex angle bisector. If a line
    joining two vertices is the bisector at one endpoint, it is therefore automatically the
    bisector at the other endpoint too."""
    V=VALL[:n];out=set()
    for ln in explicit_bisector_lines_mixed(conds,inputanglekeys,n):
        u,v=ln[0],ln[1]
        for center,other in [(u,v),(v,u)]:
            ci=V.index(center);pr=V[(ci-1)%n];nx=V[(ci+1)%n]
            a1=canonical_angle(pr+center+other);a2=canonical_angle(other+center+nx)
            if a1!=a2:out.add(tuple(sorted([a1,a2])))
    return out


def contact_chord_parallel_halfangle_trivial(conds,hit,n):
    """Tangent-chord artifact. If a cyclic diagonal-angle supplement makes half of an
    input whole angle equal to half the supplement of the interior angle at v, then a line
    making that half-angle with a side at v is parallel to the contact chord around v."""
    if hit[0]!='para' or ',' not in str(hit[1]):return False
    V=VALL[:n]
    basequads=expected_cyclic_closure({''.join(sorted(c[1])) for c in conds if c[0]=='cyc4'})
    supps=set()
    for q in basequads:
        supps |= gpu_miner.cyc_quad_suppkeys_gpu(q)
    for c in conds:
        if c[0]!='ang2':continue
        whole,half=c[1],c[2]
        if len(whole)!=3 or len(half)!=3:continue
        # whole is supplementary to a polygon interior angle at v
        for q in basequads:
            for pr in gpu_miner.cyc_quad_suppkeys_gpu(q):
                if whole not in pr:continue
                other=pr[0] if pr[1]==whole else pr[1]
                v=other[1]
                iv=V.index(v) if v in V else -1
                if iv<0:continue
                # other must literally be the interior angle formed by the two polygon sides at v
                if ''.join(sorted([other[0],other[2]]))!=''.join(sorted([V[(iv-1)%n],V[(iv+1)%n]])):continue
                # contact chord around v
                t1='t'+V[(iv-1)%n]+v;t2='t'+v+V[(iv+1)%n]
                if ','.join(sorted([t1,t2]))!=hit[1]:continue
                # half-angle must be at a neighboring vertex u, comparing target external ray with side uv
                hu=half[1]
                if abs(V.index(hu)-iv) not in (1,n-1):continue
                target=hit[2]
                if hu not in target:continue
                ext=(set(target)-{hu}).pop()
                if len(target)!=2 or ext not in half:continue
                if v not in half:continue
                return True
    return False


def tangential_kite_bisector_pencil_trivial(hit,conds,inputanglekeys,n):
    """If a distance-2 diagonal uv of a tangential polygon is an internal bisector,
    it is a symmetry axis of the tangential quadrilateral obtained by extending the
    sides before u and after v. The opposite vertex connector is then perpendicular to uv,
    and the associated perpendicular pencils are just altitude/orthocenter tautologies."""
    if hit[0]!='pencil':return False
    V=VALL[:n];lines=set(str(hit[1]).split(','))
    for uv in explicit_bisector_lines_mixed(conds,inputanglekeys,n):
        if len(uv)!=2:continue
        u,v=uv
        if u not in V or v not in V:continue
        for uu,vv in [(u,v),(v,u)]:
            iu,iv=V.index(uu),V.index(vv)
            if (iv-iu)%n!=2:continue
            m=V[(iu+1)%n];a=V[(iu-1)%n];z=V[(iv+1)%n]
            side1=''.join(sorted(a+uu));side2=''.join(sorted(vv+z));axis=''.join(sorted(uu+vv))
            pm='p'+m+axis
            if lines=={side1,side2,pm}:return True
            alt1='p'+uu+side2;alt2='p'+vv+side1
            if lines=={alt1,alt2,pm}:return True
    return False


def tangential_xeq_object_trivial(hit,scanconds,n):
    """Consequences of forced equality x_u=x_v of tangent lengths.
    Then I is on the perpendicular bisector of uv; for adjacent u,v the outer touchpoint
    connector t(prev(u)u),t(v next(v)) is parallel to uv by an isosceles-trapezoid chase."""
    xs=tangential_forced_x_equalities(scanconds,n)
    if not xs:return False
    V=VALL[:n]
    for uv in xs:
        u,v=uv[0],uv[1]
        # touchpoint connector parallel artifact for consecutive polygon vertices u,v
        if abs(V.index(u)-V.index(v)) in (1,n-1):
            # orient u before v cyclically
            if (V.index(v)-V.index(u))%n!=1:u,v=v,u
            iu,iv=V.index(u),V.index(v)
            t1='t'+V[(iu-1)%n]+u;t2='t'+v+V[(iv+1)%n]
            pair=','.join(sorted([t1,t2]))
            if hit[0]=='para' and hit[1]==pair and ''.join(sorted(hit[2]))==''.join(sorted(uv)):return True
            if hit[0]=='tconcyc' and hit[1]==pair and ''.join(sorted(hit[2]))==''.join(sorted(uv)):return True
        # I/circumcenter perpendicular-bisector artifact
        if hit[0]=='perp' and ',' in str(hit[1]) and ''.join(sorted(hit[2]))==''.join(sorted(uv)):
            objs=hit[1].split(',')
            def onpb(nm):
                if nm=='I':return True
                if nm.startswith('O') and u in nm[1:] and v in nm[1:]:return True
                return False
            if all(onpb(x) for x in objs):return True
    return False


def bisector_reflection_connector_trivial(hit,conds,inputanglekeys,n):
    """Reflection across a forced vertex-vertex angle bisector uv swaps the two hull sides at u
    and the two at v. Hence intersections of corresponding swapped side pairs are mirror images
    and their connector is perpendicular to uv."""
    if hit[0]!='perp' or ',' not in str(hit[1]):return False
    try:o1,o2=hit[1].split(',',1)
    except:return False
    if not (o1.startswith('X') and o2.startswith('X')):return False
    l1=gpu_miner.parse_xobject(o1);l2=gpu_miner.parse_xobject(o2)
    if not l1 or not l2:return False
    V=VALL[:n];target=''.join(sorted(hit[2]))
    for ln in explicit_bisector_lines_mixed(conds,inputanglekeys,n):
        if ln!=target:continue
        u,v=ln[0],ln[1]
        def neighs(z):
            i=V.index(z);return {V[(i-1)%n],V[(i+1)%n]}
        nu,nv=neighs(u),neighs(v)
        # each object must use one side incident to u and one incident to v, occupying opposite mirror branches
        def branch(lines):
            su=[x for x in lines if u in x and len(set(x)&nu)==1]
            sv=[x for x in lines if v in x and len(set(x)&nv)==1]
            if len(su)!=1 or len(sv)!=1:return None
            return (nu-set(su[0])-{u} if False else (set(su[0])-{u}).pop(),(set(sv[0])-{v}).pop())
        b1=branch(l1);b2=branch(l2)
        if b1 and b2 and b1[0]!=b2[0] and b1[1]!=b2[1]:return True
    return False


def tangential_forced_bisector_object_trivial(hit,conds,inputanglekeys,n):
    """If a vertex-vertex line is input-forced as an internal bisector in a tangential polygon,
    it passes through the incenter and is a bisector at both endpoints. Hence concurrent
    angle-bisector pencils and symmetry perpendiculars of adjacent touchpoint chords are tautological."""
    lines=explicit_bisector_lines_mixed(conds,inputanglekeys,n)
    if not lines:return False
    if hit[0]=='pencil':
        parts=set(hit[1].split(','))
        for ln in lines:
            if ln in parts and sum(x.startswith('g') for x in parts)>=1:return True
    if hit[0]=='perp' and ',' in str(hit[1]):
        a,b=hit[1].split(',',1)
        if a.startswith('t') and b.startswith('t') and len(a)>=3 and len(b)>=3:
            shared=set(a[1:])&set(b[1:])
            if len(shared)==1:
                v=next(iter(shared))
                tgt=''.join(sorted(hit[2]))
                for ln in lines:
                    if v in ln and tgt==ln:return True
    return False


def brianchon_orthocenter_pencil_trivial(hit,scanconds,n):
    """Tangential-hexagon Brianchon orthocenter collapse. If AD,BE,CF concur at X,
    perpendiculars from endpoints C,D to the opposite Brianchon lines meet at the orthocenter
    of triangle XCD; when BE⊥CD that orthocenter lies on BE."""
    if hit[0]!='pencil' or n!=6:return False
    parts=set(hit[1].split(','))
    mains=['AD','BE','CF']
    for l1,l2,l3 in [(mains[i],mains[j],mains[3-i-j]) for i in range(3) for j in range(3) if len({i,j,3-i-j})==3]:
        for c in l2:
            for d in l1:
                if c==d:continue
                p1='p'+c+l1;p2='p'+d+l2
                cd=''.join(sorted(c+d))
                if p1 in parts and p2 in parts and l3 in parts:
                    if any(x[0]=='perp' and {''.join(sorted(x[1])),''.join(sorted(x[2]))}=={l3,cd} for x in scanconds):return True
    return False


def tangential_forced_x_equalities(conds,n):
    """Exact linear algebra in tangent lengths x_i. Side V_iV_{i+1}=x_i+x_{i+1};
    diagonals are independent slack variables. Return vertex-index pairs whose tangent
    lengths are forced equal by input length sum/equality conditions."""
    import sympy as sp
    V=VALL[:n];x=sp.symbols('x0:'+str(n))
    pairs=list(combinations(range(n),2));d=sp.symbols('d0:'+str(len(pairs)))
    dmap={p:d[k] for k,p in enumerate(pairs)}
    def exprseg(sg):
        i,j=V.index(sg[0]),V.index(sg[1])
        if (j-i)%n==1 or (i-j)%n==1:return x[i]+x[j]
        return dmap[tuple(sorted((i,j)))]
    rows=[]
    for c in conds:
        if c[0]=='eq':rows.append(exprseg(c[1])-exprseg(c[2]))
        elif c[0]=='sum':rows.append(exprseg(c[1])+exprseg(c[2])-exprseg(c[3])-exprseg(c[4]))
    if not rows:return set()
    syms=list(x)+list(d)
    M=sp.Matrix([[sp.expand(r).coeff(s) for s in syms] for r in rows])
    base=M.rank();out=set()
    for i,j in combinations(range(n),2):
        v=[0]*len(syms);v[i]=1;v[j]=-1
        if M.vstack(M,sp.Matrix([v])).rank()==base:out.add((i,j))
    return {"".join(sorted(V[i]+V[j])) for i,j in out}

def tangential_angle_length_trivial(conds,hit,n):
    """In a tangential polygon tangent length x_v=r cot(angle_v/2). If input length
    linear algebra forces x_u=x_v, equality of the two interior angles at u,v is immediate."""
    if hit[0]!='vang':return False
    xs=tangential_forced_x_equalities(conds,n)
    if not xs:return False
    V=VALL[:n]
    centers=[]
    for a in hit[1:]:
        if len(a)!=3:return False
        v=a[1];vi=V.index(v)
        if ''.join(sorted(a[0]+a[2]))!=''.join(sorted(V[(vi-1)%n]+V[(vi+1)%n])):return False
        centers.append(v)
    return ''.join(sorted(centers)) in xs


def bisector_linecoin_input_trivial(hit,conds,inputanglekeys,n):
    """In a tangential polygon, a vertex-vertex line forced as an angle bisector at one end is
    automatically the bisector at the other (both pass through the incenter)."""
    if hit[0]!='linecoin':return False
    parts=set(hit[1].split(','))
    for ln in explicit_bisector_lines_mixed(conds,inputanglekeys,n):
        u,v=ln[0],ln[1]
        if ln in parts and 'g'+u in parts and 'g'+v in parts:return True
    return False


def incenter_bisector_input_trivial(hit,inputanglekeys,n,conds=None):
    """If input half-angle conditions make a diagonal/side through a hull vertex its internal
    angle bisector, then the tangential incenter I lies on that line by definition. Hits merely
    restating collinearity/parallelism of objects already on that line are trivial."""
    if 'I' not in str(hit):return False
    lines=set(gpu_miner.input_internal_bisector_lines(inputanglekeys,n).values())
    V=VALL[:n]
    def ray_inside(v,a,b,c):
        if len({v,a,b,c})<4 or v not in V or a not in V or b not in V or c not in V:return False
        order=[x for x in V if x!=v]
        ia=order.index(a);ib=order.index(b)
        # walk the boundary chain from a to b that avoids v; vertices on it lie inside angle avb
        cur=ia;chain=[]
        while cur!=ib:
            chain.append(order[cur]);cur=(cur+1)%len(order)
        chain.append(order[cur])
        return c in chain[1:-1]
    for c in (conds or []):
        if c[0]!='ang2':continue
        whole,half=c[1],c[2]
        if whole[1]!=half[1]:continue
        v=whole[1]
        ew={whole[0],whole[2]};eh={half[0],half[2]}
        sh=list(ew&eh)
        if len(sh)!=1:continue
        new=list(eh-ew)
        if len(new)!=1:continue
        a=(ew-{sh[0]}).pop();w=new[0]
        if ray_inside(v,a,sh[0],w) or ray_inside(v,sh[0],a,w):lines.add(canonical_seg(v,w))
    if not lines:return False
    def obj_on_line(nm,ln):
        if nm==ln:return True
        pr=gpu_miner.parse_xobject(nm)
        return bool(pr and ln in pr)
    if hit[0]=='on' and len(hit)>=3 and hit[1]=='I' and canonical_seg(*hit[2]) in lines:return True
    if hit[0] in ('para','perp') and len(hit)>=3:
        objs=str(hit[1]).split(',');seg=canonical_seg(*hit[2])
        if 'I' in objs and seg in lines and all(o=='I' or obj_on_line(o,seg) for o in objs):return True
    if hit[0]=='coll3' and len(hit)>=4 and hit[1]=='I':
        n1,n2=hit[2],hit[3]
        for ln in lines:
            if obj_on_line(n1,ln) and obj_on_line(n2,ln):return True
    return False


def tangential_additive_trivial(conds,hit,n):
    """Formal tangent-length substitution for additive length relations in a tangential polygon.
    Polygon side V_iV_{i+1} is x_i+x_{i+1}; diagonals remain independent symbols. If the
    target vector lies in the span of input additive vectors after this substitution, the hit
    is immediate tangent-length algebra."""
    if hit[0]!='vsum':return False
    V=VALL[:n]
    sideidx={canonical_seg(V[i],V[(i+1)%n]):(i,(i+1)%n) for i in range(n)}
    syms=['x%d'%i for i in range(n)]
    def termsig(seg):
        sg=canonical_seg(*seg)
        if sg in sideidx:
            i,j=sideidx[sg];return (('x%d'%i,1),('x%d'%j,1))
        if sg not in syms:syms.append(sg)
        return ((sg,1),)
    def vec(terms):
        d={}
        for sg,coef in terms:
            for x,e in termsig(sg):d[x]=d.get(x,0)+coef*e
        return d
    rows=[];allsyms=set()
    def addrow(rr):
        vv=vec(rr);rows.append(vv);allsyms.update(vv)
    for c in conds:
        if c[0]=='eq':addrow([(c[1],1),(c[2],-1)])
        elif c[0]=='sum':addrow([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)])
    tv=vec([(hit[1][0],1),(hit[1][1],1),(hit[2][0],-1),(hit[2][1],-1)])
    allsyms.update(tv)
    if not rows:return False
    names=sorted(allsyms);ix={x:i for i,x in enumerate(names)}
    def dense(v):
        z=np.zeros(len(names))
        for x,e in v.items():z[ix[x]]=e
        return z
    R=np.array([dense(v) for v in rows],dtype=float).T;t=dense(tv)
    if not np.any(t):return True
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.column_stack([R,t]),tol=1e-9)


def tangential_worker(wid,n,nfams,k,seed,batch=512):
    rng=np.random.RandomState(seed+wid*9173);device='cuda' if torch.cuda.is_available() else 'cpu'
    for f in range(nfams):
        conds=rand_mixed_conds(rng,n,k)
        if conds is None:continue
        # tangential polygons are already metrically constrained; pure parallel conditions overcollapse
        if any(c[0]=='para' for c in conds):continue
        if adjacent_side_eq(conds,n):continue
        if any(c[0]=='areasum' and gpu_miner.universal_area_relation([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)],n) for c in conds):continue
        tag='mxw%d-f%d-n%d'%(wid,f,n)
        if any(gpu_miner.hidden_parallel_areasum(c,n) is not None for c in conds):print(tag,'hidden-parallel-areasum',flush=True);continue
        if gpu_miner.linear_area_hidden_parallel_equalities(conds,n):print(tag,'linear-area-hidden-parallel',sorted(gpu_miner.linear_area_hidden_parallel_equalities(conds,n)),flush=True);continue
        if gpu_miner.linear_area_hidden_midpoint_equalities(conds,n):print(tag,'linear-area-hidden-midpoint',sorted(gpu_miner.linear_area_hidden_midpoint_equalities(conds,n)),flush=True);continue
        if any(gpu_miner.affine_rank2_areasum(c,n) for c in conds):print(tag,'affine-rank2-areasum',flush=True);continue
        try:
            z0=seeds_tangent(batch,n,rng,device)
            z,mx=lm_tsolve(conds,n,z0)
            good=(mx<2e-7).detach().cpu().numpy();zz=z.detach().cpu().numpy();raw=[]
            for q in np.where(good)[0]:
                P0=tpoints_np(zz[q],n)
                if P0 is None or not np.isfinite(P0).all():continue
                # normalize affine position only for scan readability (rotation/translation invariant)
                if not convex_hull_order(P0,n) or degenerate(P0,n):continue
                if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08:continue
                if np.linalg.norm(P0).max()>80:continue
                raw.append(P0)
                if len(raw)>=60:break
            cands=[]
            for P0 in greedy_diverse(raw,12):
                # nearest angular seed is not recovered from P; use original z row
                pass
            # refine using z rows matched to accepted raw order
            cands=[]
            for q in np.where(good)[0]:
                P0=tpoints_np(zz[q],n)
                if P0 is None or not any(np.linalg.norm(P0.flatten()-R.flatten())<1e-9 for R in raw):continue
                P=refine_tangent(zz[q],conds,n)
                if P is not None and convex_hull_order(P,n) and not degenerate(P,n):cands.append(P)
                if len(greedy_diverse(cands,8))>=8 and len(cands)>12:break
            inst=greedy_diverse(cands,8)
        except Exception as ex:
            print(tag,'gpu-error',repr(ex),flush=True);continue
        if len(inst)<6:
            print(tag,'underdet',len(inst),flush=True);continue
        symct=sum(1 for P in inst if symmetry_axis(P,n))
        if symct>=len(inst)-1:print(tag,'symmetric-degenerate',flush=True);continue
        inputkeys,inputanglekeys,eqclasses,trivialquads=input_keys_and_filters(conds,n)
        inputkeys,inputanglekeys,eqclasses,trivialquads=augment_cyc_filters(conds,inputkeys,inputanglekeys,eqclasses,trivialquads)
        basequads=expected_cyclic_closure({"".join(sorted(c[1])) for c in conds if c[0]=="cyc4"})
        impeq,augconds=gpu_miner.implied_equalities_metric(conds,n)
        scanconds=list(augconds)
        for q in sorted(basequads):
            scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
            for ak in sorted(cyc_quad_anglekeys(q)):scanconds.append(('ang',ak[0],ak[1]))
        for _ak in sorted(gpu_miner.cyclic_fan_triangle_anglekeys(scanconds,basequads,n)):
            scanconds.append(('ang',_ak[0],_ak[1]))
        _ik0,_iak0,_ie0,_it0=input_keys_and_filters(scanconds,n)
        for ak in sorted(tangential_bisector_transfer_keys(scanconds,_iak0,n)):
            scanconds.append(('ang',ak[0],ak[1]))
        axes=gpu_miner.forced_reflection_axes(augconds,n)
        if axes:print(tag,'forced-reflection-axis',axes,flush=True);continue
        eqtris=gpu_miner.forced_equilateral_triangles(augconds,n)
        if eqtris:print(tag,'forced-equilateral',eqtris,flush=True);continue
        if gpu_miner.equal_side_chain_trivial(augconds,n):print(tag,'equal-side-chain-collapse',flush=True);continue
        if gpu_miner.equichain_product_trivial(augconds,n):print(tag,'equichain-product-collapse',flush=True);continue
        scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
        scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=augment_cyc_filters(augconds,scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads)
        chordseqs=gpu_miner.cyclic_inscribed_chord_equalities(basequads,scaninputanglekeys,n)
        if chordseqs:
            for ep in sorted(chordseqs):scanconds.append(('eq',ep[0],ep[1]))
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=augment_cyc_filters(augconds,scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads)
        chordangkeys=gpu_miner.cyclic_equal_chord_anglekeys(basequads,scaninputkeys,n)
        if chordangkeys:
            for ak in sorted(chordangkeys):scanconds.append(('ang',ak[0],ak[1]))
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=augment_cyc_filters(augconds,scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads)
        for m1,m2 in sorted(gpu_miner.pure_multiplicative_log_equalities(scanconds,n)):
            scanconds.append(('prod',m1[0],m1[1],m2[0],m2[1]))
        if scantrivialquads-expected_cyclic_closure(basequads):print(tag,'cyclic-input-trivial',sorted(scantrivialquads-expected_cyclic_closure(basequads)),flush=True);continue
        if trivialquads-expected_cyclic_closure(basequads):print(tag,'cyclic-input-trivial',sorted(trivialquads-expected_cyclic_closure(basequads)),flush=True);continue
        vworlds=[vertex_relations(P,n,scaninputkeys,scaneqclasses) for P in inst];vcommon=set.intersection(*vworlds)
        inputprodkeys=canon_products({prodkey4(c[1],c[2],c[3],c[4]) for c in scanconds if c[0]=='prod'},scaninputkeys)
        inputsumkeys={tuple(sorted(gpu_miner.canon_sum_key((tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))),scaninputkeys))) for c in conds if c[0]=='sum'}
        inputareakeys={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='area'}
        inputprod3keys={gpu_miner.canon_prod3_key((c[1],c[2],c[3]),(c[4],c[5],c[6]),scaninputkeys) for c in conds if c[0]=='prod3'}
        inputptolkeys={gpu_miner.canon_ptol_key((c[1],c[2]),(c[3],c[4]),(c[5],c[6]),scaninputkeys) for c in conds if c[0]=='ptol'}
        for c in conds:
            if c[0]=='cyc4':
                q=c[1]
                inputptolkeys.add(gpu_miner.canon_ptol_key((q[0]+q[1],q[2]+q[3]),(q[1]+q[2],q[0]+q[3]),(q[0]+q[2],q[1]+q[3]),scaninputkeys))
        inputareasumkeys={gpu_miner.canon_areasum_key((c[1],c[2]),(c[3],c[4])) for c in conds if c[0]=='areasum'}
        aworlds=[vertex_angle_concyc(P,n,scaninputanglekeys,scantrivialquads)|vertex_product_relations(P,n,inputprodkeys,scaninputkeys)|gpu_miner.vertex_area_sum_relations(P,n,inputsumkeys,inputareakeys,scaninputkeys)|gpu_miner.vertex_prod3_relations(P,n,inputprod3keys,scaninputkeys)|gpu_miner.vertex_ptol_relations(P,n,inputptolkeys,scaninputkeys)|gpu_miner.vertex_areasum_relations(P,n,inputareasumkeys) for P in inst]
        acommon=set.intersection(*aworlds)
        oworlds=[scan3_fast(P,n)|scan_mixed_incenter(P,n,conds)|scan_tangent_touchpoints(P,n) for P in inst];ocommon=set.intersection(*oworlds)
        xmap=isosceles_x_map(scaninputanglekeys)
        cmap=circumcenter_vertex_coincidences(eqclasses,n)
        xoncirc=gpu_miner.persistent_x_on_vertex_circles(inst,n)
        suppseeds=set()
        for c0 in conds:
            if c0[0]=='cyc4':suppseeds |= gpu_miner.cyc_quad_suppkeys_gpu(c0[1])
        anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure(scaninputanglekeys,suppseeds)
        zigkeys=gpu_miner.zigzag_incenter_vertex_equalities(anglefind,n)|gpu_miner.tangential_equal_adjacent_side_vertex_angles(scanconds,n)
        if zigkeys:
            for ak in sorted(zigkeys):scanconds.append(('ang',ak[0],ak[1]))
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=augment_cyc_filters(augconds,scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads)
            anglefind,angsuppkeys=gpu_miner.angle_eq_supp_closure(scaninputanglekeys,suppseeds)
        ocommon={h for h in ocommon if not object_hit_input_trivial(h,xmap,scaninputanglekeys) and not line_hit_input_trivial(h,scaninputkeys,scaninputanglekeys,n) and not hit_uses_center_coincidence(h,cmap) and not incenter_bisector_input_trivial(h,scaninputanglekeys,n,scanconds) and not gpu_miner.radius_after_hidden_cyclicity_trivial(h,xoncirc) and not gpu_miner.xoncirc_angle_chase_trivial(h,anglefind,angsuppkeys,basequads) and not gpu_miner.vertex_concyc_angle_chase_trivial(h,anglefind,angsuppkeys) and not gpu_miner.ang2_perp_bisector_linecoin_trivial(scanconds,h,anglefind,angsuppkeys) and not bisector_linecoin_input_trivial(h,scanconds,scaninputanglekeys,n) and not gpu_miner.connector_direction_input_trivial(h,scanconds,n,brianchon=(n==6)) and not brianchon_orthocenter_pencil_trivial(h,scanconds,n) and not brianchon_radical_perp_trivial(h,conds,n) and not gpu_miner.tangent_reim_concyc_trivial(h,scaninputanglekeys,basequads,n) and not tangential_forced_bisector_object_trivial(h,scanconds,scaninputanglekeys,n) and not bisector_reflection_connector_trivial(h,scanconds,scaninputanglekeys,n) and not tangential_xeq_object_trivial(h,scanconds,n) and not contact_chord_parallel_halfangle_trivial(scanconds,h,n) and not gpu_miner.orthology_product_rotation_trivial(h,scanconds) and not tangential_kite_bisector_pencil_trivial(h,scanconds,scaninputanglekeys,n)}
        ocommon={h for h in ocommon if not tangential_universal(h,n)[0] and not brianchon_angle_transfer(h,scaninputanglekeys,n)}
        vcommon={h for h in vcommon if not gpu_miner.side_angle_collinearity_trivial(scanconds,h,n) and not gpu_miner.supplementary_chord_concyc_trivial(scanconds,h,n) and not gpu_miner.hidden_parallel_scan_trivial(scanconds,h,n) and not veq_sum_trivial(h,scanconds,scaneqclasses) and not gpu_miner.multiplicative_trivial(scanconds,h,n) and not gpu_miner.additive_product_trivial(scanconds,h,scaninputkeys) and not gpu_miner.additive_sum_trivial(scanconds,h,scaninputkeys) and not tangential_additive_trivial(scanconds,h,n) and not gpu_miner.additive_area_trivial(scanconds,h,n) and not tangential_angle_length_trivial(scanconds,h,n) and not gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,n) and not (gpu_miner.additive_product_linear_trivial(scanconds,h,n) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,n)) and not gpu_miner.parallel_alternate_angle_trivial(scanconds,h,n)}
        vcommon={h for h in vcommon if not gpu_miner.reflection_symmetry_dimension_trap(conds,h,n)}
        acommon={h for h in acommon if not gpu_miner.reflection_symmetry_dimension_trap(conds,h,n)}
        if sum_difference_collapse(scanconds,vcommon,scaneqclasses):print(tag,'sum-difference-collapse',flush=True);continue
        if gpu_miner.structural_simple_collapse(vcommon):print(tag,'structural-simple-collapse',flush=True);continue
        if gpu_miner.angle_cluster_collapse(acommon):print(tag,'angle-cluster-collapse',flush=True);continue
        vcommon={h for h in vcommon if not gpu_miner.dihedral_problem57_duplicate(conds,h,n)}
        simaps=aa_similarity_maps(conds,n);acommon={h for h in acommon if not vprod_similarity_trivial(h,simaps) and not gpu_miner.angle_subtraction_trivial(conds,h) and not (h[0]=='vang' and (gpu_miner.input_implies_angle_equality(scanconds,h[1],h[2]) or gpu_miner.fan_angle_linear_trivial(scanconds,h[1],h[2],n))) and not (h[0]=='vang' and gpu_miner.directed_angle_chase_trivial(scanconds,basequads,h,n)) and not gpu_miner.ang2_bisector_trivial(conds,h) and not gpu_miner.area_product_angle_trivial(conds,h) and not gpu_miner.area_angle_product_trivial(scanconds,h,n) and not (h[0]=='varea' and gpu_miner.input_implies_area_equality(conds,h[1],h[2])) and not tangential_side_angle_trivial(conds,h,n) and not gpu_miner.multiplicative_trivial(scanconds,h,n) and not gpu_miner.additive_product_trivial(scanconds,h,scaninputkeys) and not gpu_miner.additive_sum_trivial(scanconds,h,scaninputkeys) and not tangential_additive_trivial(scanconds,h,n) and not gpu_miner.additive_area_trivial(scanconds,h,n) and not tangential_angle_length_trivial(scanconds,h,n) and not gpu_miner.multiplicative_linear_eq_trivial(scanconds,h,n) and not (gpu_miner.additive_product_linear_trivial(scanconds,h,n) or gpu_miner.scaled_ptol_multiplicative_trivial(scanconds,h,n)) and not gpu_miner.parallel_alternate_angle_trivial(scanconds,h,n)}
        ocommon={h for h in ocommon if not gpu_miner.concyc_trivial_by_angle_closure(h,acommon,scaninputanglekeys,scanconds)}
        ocommon={h for h in ocommon if not (h[0]=='pencil' and all(x.startswith('g') for x in h[1].split(',')))}
        ocommon={h for h in ocommon if not gpu_miner.linecoin_bisector_input(h,conds) and not gpu_miner.circumcenter_pencil_trivial(scanconds,h,n) and not gpu_miner.circumcenter_chord_collinearity_trivial(h)}
        ocommon={h for h in ocommon if not mixed_center_trivial(h,basequads,n) and not circumcenter_connector_direction_trivial(h,basequads,scanconds,n)}
        univI=random_tangential_universal_i(n)
        ocommon={h for h in ocommon if not ('I' in str(h) and h in univI)}
        univT=random_tangential_universal_touch(n)
        ocommon={h for h in ocommon if h not in univT}
        if len(ocommon)>100:print(tag,'object-explosion',len(ocommon),flush=True);continue
        if vcommon or acommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'AHITS',len(acommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:10]:print('  VHIT',tag,c,flush=True)
            for c in sorted(acommon)[:10]:print('  AHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:10]:print('  OHIT',tag,c,flush=True)
        else:print(tag,'barren',flush=True)

if __name__=='__main__':
    tangential_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]) if len(sys.argv)>6 else 768)
