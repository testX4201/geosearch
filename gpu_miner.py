"""GPU batched random-family miner for conditional pentagons/hexagons.
Adds angle-equality and length-product conditions to the eq/para/perp grammar.
"""
import sys, time
import numpy as np
import torch
from itertools import combinations,permutations
from scipy.optimize import least_squares
from miner3 import (unpack, convex_hull_order, degenerate, symmetry_axis,
                    scan3_fast, vertex_relations, implication_closure,
                    perp_linearly_trivial, implied_eqs_bisector)

VALL='ABCDEF'

def canonical_seg(a,b):
    return ''.join(sorted(a+b))

def canonical_angle(t):
    a,b,c=t[0],t[1],t[2]
    return a+b+c if a<c else c+b+a

def segvec_np(P,s):
    V=VALL[:P.shape[0]]
    return P[V.index(s[0])]-P[V.index(s[1])]

def cpu_resid(P,conds):
    V=VALL[:P.shape[0]]
    out=[]
    def _hline(a,b):
        pa=P[V.index(a)];pb=P[V.index(b)]
        return np.cross(np.r_[pa,1.0],np.r_[pb,1.0])
    for c in conds:
        if c[0]=='conc3':
            l1=_hline(c[1][0],c[1][1]);l2=_hline(c[2][0],c[2][1]);l3=_hline(c[3][0],c[3][1])
            x=np.cross(l1,l2)
            out.append(float((x@l3)/(abs(x[2])+1e-9)))
        elif c[0]=='eq':
            v1=segvec_np(P,c[1]);v2=segvec_np(P,c[2])
            out.append(v1@v1-v2@v2)
        elif c[0] in ('para','perp'):
            v1=segvec_np(P,c[1]);v2=segvec_np(P,c[2])
            out.append(np.cross(v1,v2) if c[0]=='para' else v1@v2)
        elif c[0]=='area':
            def ar(t):
                a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
            out.append(ar(c[1])**2-ar(c[2])**2)
        elif c[0]=='areasum':
            def ar(t):
                a=P[V.index(t[0])];b=P[V.index(t[1])];d=P[V.index(t[2])]
                return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
            out.append(ar(c[1])+ar(c[2])-ar(c[3])-ar(c[4]))
        elif c[0]=='ang':
            def acosang(t):
                b=V.index(t[1])
                v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
                return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))
            out.append(acosang(c[1])-acosang(c[2]))
        elif c[0]=='ang2':
            # angle c[1] is twice angle c[2]; compare cosines of the half-angle, injective on convex angles
            def acosang(t):
                b=V.index(t[1])
                v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
                return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))
            out.append(np.sqrt(max(0.0,(1+acosang(c[1]))/2))-acosang(c[2]))
        elif c[0]=='prod':
            def ss(s):
                v=segvec_np(P,s);return v@v
            out.append(ss(c[1])*ss(c[2])-ss(c[3])*ss(c[4]))
        elif c[0]=='prod3':
            def ln(s):
                v=segvec_np(P,s);return np.sqrt(v@v)
            out.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
        elif c[0]=='ptol':
            def ln(s):
                v=segvec_np(P,s);return np.sqrt(v@v)
            out.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
        elif c[0]=='cyc4':
            def acosang(t):
                b=V.index(t[1])
                v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
                return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))
            q=c[1]
            out.append(acosang(q[0]+q[1]+q[2])+acosang(q[2]+q[3]+q[0]))
        elif c[0]=='sum':
            def ln(s):
                v=segvec_np(P,s);return np.sqrt(v@v)
            out.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
    return np.array(out)

def unpack_torch(z,n,batch):
    P=torch.zeros((batch,n,2),dtype=z.dtype,device=z.device)
    P[:,0,0]=0;P[:,0,1]=0;P[:,1,0]=1;P[:,1,1]=0
    q=0
    for i in range(2,n):
        P[:,i,0]=z[:,q];P[:,i,1]=z[:,q+1];q+=2
    return P

def make_resid_torch(conds,n):
    V=VALL[:n]
    idx={ch:i for i,ch in enumerate(V)}
    def single(z):
        zero=z.sum()*0.0
        one=zero+1.0
        rows=[torch.stack([zero,zero]),torch.stack([one,zero])]
        q=0
        for i in range(2,n):
            rows.append(torch.stack([z[q],z[q+1]]));q+=2
        P=torch.stack(rows)
        rs=[]
        def sv(s): return P[idx[s[0]]]-P[idx[s[1]]]
        def hline(a,b):
            pa=P[idx[a]];pb=P[idx[b]]
            ha=torch.stack([pa[0],pa[1],one]);hb=torch.stack([pb[0],pb[1],one])
            return torch.cross(ha,hb)
        for c in conds:
            if c[0]=='conc3':
                l1=hline(c[1][0],c[1][1]);l2=hline(c[2][0],c[2][1]);l3=hline(c[3][0],c[3][1])
                xx=torch.cross(l1,l2)
                rs.append((xx*l3).sum()/(torch.abs(xx[2])+1e-12))
            elif c[0]=='eq':
                v1=sv(c[1]);v2=sv(c[2]);rs.append((v1*v1).sum()-(v2*v2).sum())
            elif c[0]=='para':
                v1=sv(c[1]);v2=sv(c[2]);rs.append(v1[0]*v2[1]-v1[1]*v2[0])
            elif c[0]=='perp':
                v1=sv(c[1]);v2=sv(c[2]);rs.append((v1*v2).sum())
            elif c[0]=='area':
                def ar(t):
                    a=P[idx[t[0]]];b=P[idx[t[1]]];d=P[idx[t[2]]]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])**2-ar(c[2])**2)
            elif c[0]=='areasum':
                def ar(t):
                    a=P[idx[t[0]]];b=P[idx[t[1]]];d=P[idx[t[2]]]
                    return ((b[0]-a[0])*(d[1]-a[1])-(b[1]-a[1])*(d[0]-a[0]))/2
                rs.append(ar(c[1])+ar(c[2])-ar(c[3])-ar(c[4]))
            elif c[0] in ('ang','ang2'):
                def acosang(t):
                    b=idx[t[1]]
                    v1=P[idx[t[0]]]-P[b];v2=P[idx[t[2]]]-P[b]
                    return (v1*v2).sum()/torch.sqrt(((v1*v1).sum())*((v2*v2).sum())+1e-30)
                if c[0]=='ang':rs.append(acosang(c[1])-acosang(c[2]))
                else:rs.append(torch.sqrt((1+acosang(c[1]))/2+1e-30)-acosang(c[2]))
            elif c[0]=='prod':
                def ss(s):
                    v=sv(s);return (v*v).sum()
                rs.append(ss(c[1])*ss(c[2])-ss(c[3])*ss(c[4]))
            elif c[0]=='prod3':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])*ln(c[3])-ln(c[4])*ln(c[5])*ln(c[6]))
            elif c[0]=='ptol':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])*ln(c[2])+ln(c[3])*ln(c[4])-ln(c[5])*ln(c[6]))
            elif c[0]=='cyc4':
                def cyc_acosang(t):
                    b=idx[t[1]]
                    v1=P[idx[t[0]]]-P[b];v2=P[idx[t[2]]]-P[b]
                    return (v1*v2).sum()/torch.sqrt(((v1*v1).sum())*((v2*v2).sum())+1e-30)
                q=c[1]
                rs.append(cyc_acosang(q[0]+q[1]+q[2])+cyc_acosang(q[2]+q[3]+q[0]))
            elif c[0]=='sum':
                def ln(s):
                    v=sv(s);return torch.sqrt((v*v).sum()+1e-30)
                rs.append(ln(c[1])+ln(c[2])-ln(c[3])-ln(c[4]))
        return torch.stack(rs)
    return single

def lm_solve(conds,n,z0,iters=24):
    batch,nvar=z0.shape
    fres=make_resid_torch(conds,n)
    z=z0.detach().clone()
    lam=torch.full((batch,),3e-2,dtype=z.dtype,device=z.device)
    eye=torch.eye(nvar,dtype=z.dtype,device=z.device)[None]
    jacsingle=torch.func.jacrev(fres)
    for _ in range(iters):
        R=torch.vmap(fres)(z)
        loss=(R*R).sum(1)
        J=torch.vmap(jacsingle)(z)
        JTJ=torch.einsum('bki,bkj->bij',J,J)+lam[:,None,None]*eye
        rhs=torch.einsum('bki,bk->bi',J,R)
        try:
            delta=torch.linalg.solve(JTJ,rhs)
        except Exception:
            break
        zn=z-delta
        Rn=torch.vmap(fres)(zn)
        ln=(Rn*Rn).sum(1)
        acc=(ln<loss)&torch.isfinite(ln)
        z=torch.where(acc[:,None],zn,z)
        lam=torch.where(acc,lam*0.35,lam*12).clamp(1e-11,1e8)
    with torch.no_grad():
        R=torch.vmap(fres)(z)
        mx=R.abs().max(dim=1).values
    return z.detach(),mx.detach()

def seeds_torch(batch,n,rng,device):
    # broad convex-ish seeds: random angular gaps on a circle plus radial jitter
    e=-np.log(rng.rand(batch,n)+1e-12)
    gaps=e/e.sum(axis=1,keepdims=True)*2*np.pi
    ang=np.cumsum(gaps,axis=1)-gaps[:,0:1]
    rr=np.exp(rng.normal(scale=0.18,size=(batch,n)))
    pts=np.stack([rr*np.cos(ang),rr*np.sin(ang)],axis=2)
    # normalize translation/rotation/scale putting A=(0,0),B=(1,0)
    pts=pts-pts[:,0:1,:]
    v=pts[:,1,:]
    ang0=np.arctan2(v[:,1],v[:,0])
    ca=np.cos(-ang0);sa=np.sin(-ang0)
    x=pts[:,:,0]*ca[:,None]-pts[:,:,1]*sa[:,None]
    y=pts[:,:,0]*sa[:,None]+pts[:,:,1]*ca[:,None]
    pts=np.stack([x,y],axis=2)
    sc=np.linalg.norm(pts[:,1,:],axis=1)
    pts=pts/sc[:,None,None]
    z=pts[:,2:,:].reshape(batch,-1)
    return torch.tensor(z,dtype=torch.float64,device=device)

def refine_cpu(P0,conds,n):
    z0=[]
    for i in range(2,n): z0.extend(P0[i])
    z0=np.array(z0,dtype=float)
    def fun(z): return cpu_resid(unpack(z,n),conds)
    try:
        sol=least_squares(fun,z0,method='trf',max_nfev=400,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        P=unpack(sol.x,n)
        if np.abs(cpu_resid(P,conds)).max()<1e-10:
            return P
    except Exception:
        pass
    return None

def greedy_diverse(cands,need=8):
    out=[]
    for P in cands:
        if len(out)==0 or min(np.linalg.norm(P.flatten()-Q.flatten()) for Q in out)>0.08:
            out.append(P)
            if len(out)>=need: break
    return out

def angle_cos(P,t):
    V=VALL[:P.shape[0]];b=V.index(t[1])
    v1=P[V.index(t[0])]-P[b];v2=P[V.index(t[2])]-P[b]
    return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))

def vertex_angle_concyc(P,n,inputanglekeys,trivialquads=None):
    V=VALL[:n]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2): triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples))
    out=set()
    for t1,t2 in combinations(triples,2):
        key=tuple(sorted([t1,t2]))
        if key in inputanglekeys: continue
        if abs(angle_cos(P,t1)-angle_cos(P,t2))<1e-9:
            out.add(('vang',)+key)
    # four-vertex concyclicity
    for quad in combinations(range(n),4):
        a,b,c,d=[P[i] for i in quad]
        # oriented-angle criterion cross ratios: use perpendicular bisector consistency determinant
        mat=np.array([
            [a[0],a[1],a@a,1],[b[0],b[1],b@b,1],[c[0],c[1],c@c,1],[d[0],d[1],d@d,1]
        ])
        if abs(np.linalg.det(mat))<1e-9:
            qname=''.join(V[i] for i in quad)
            if trivialquads is None or qname not in trivialquads:
                out.add(('vconcyc4',qname))
    return out

def angle_fan_decoys(conds,n):
    """Vertices appearing only as outer endpoints of angles centered at one common fan vertex.

    Such a vertex does not constrain the polygon shape: its ray can be chosen after the
    remaining polygon is fixed, and the angle conditions involving it eliminate by addition.
    """
    V=VALL[:n]
    out=[]
    for v in V:
        centers=[];seen=False;bad=False
        for c in conds:
            typ=c[0]
            if typ in ('ang','ang2'):
                for t in c[1:]:
                    if v not in t:continue
                    seen=True
                    if t[1]==v:
                        bad=True
                    else:
                        centers.append(t[1])
            else:
                if any(isinstance(x,str) and v in x for x in c[1:]):
                    seen=True;bad=True
        if seen and not bad and centers and len(set(centers))==1:
            out.append(v)
    return out

def classical_ptolemy_pattern(ss,n):
    """Exact convex-quadrilateral Ptolemy equality pattern (one-step classical converse)."""
    if len(ss)!=6:return False
    verts=sorted(set(''.join(ss)))
    if len(verts)!=4:return False
    V=VALL[:n];idx=sorted([V.index(x) for x in verts]);q=[V[i] for i in idx]
    def cs(a,b):return canonical_seg(a,b)
    diag={cs(q[0],q[2]),cs(q[1],q[3])}
    opp=[{cs(q[0],q[1]),cs(q[2],q[3])},{cs(q[1],q[2]),cs(q[3],q[0])}]
    got=set(canonical_seg(*x) for x in ss)
    if len(got)!=6:return False
    left={canonical_seg(*ss[0]),canonical_seg(*ss[1])};mid={canonical_seg(*ss[2]),canonical_seg(*ss[3])};right={canonical_seg(*ss[4]),canonical_seg(*ss[5])}
    return right==diag and {frozenset(left),frozenset(mid)}=={frozenset(opp[0]),frozenset(opp[1])}


def rand_gpu_conds(rng,n,k):
    V=VALL[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2): triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples))
    conds=[];usedpairs=set();usedkeys=set()
    tries=0
    while len(conds)<k and tries<300:
        tries+=1
        # nonlinear metric/circular couplings dominate; plain angle/parallel inputs are rare
        u=rng.rand()
        if u<0.03:t='ang'
        elif u<0.24:t='ang2'
        elif u<0.32:t='area'
        elif u<0.44:t='areasum'
        elif u<0.56:t='prod'
        elif u<0.67:t='prod3'
        elif u<0.78:t='ptol'
        elif u<0.87:t='sum'
        elif u<0.91:t='perp'
        elif u<0.97:t='eq'
        else:t='para'
        if t=='eq' and any(c[0]=='eq' for c in conds): continue
        if t=='prod' and any(c[0]=='prod' for c in conds): continue
        if t=='sum' and any(c[0]=='sum' for c in conds): continue
        if t=='areasum' and any(c[0]=='areasum' for c in conds): continue
        if t in ('eq','para','perp'):
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2: continue
            if t!='eq' and set(s1)&set(s2): continue
            pair=tuple(sorted([s1,s2]))
            if pair in usedpairs: continue
            key=(t,)+pair
            if key in usedkeys: continue
            usedpairs.add(pair);usedkeys.add(key);conds.append((t,s1,s2))
        elif t=='area':
            tris=list(combinations(V,3))
            tt1=tris[rng.randint(len(tris))];tt2=tris[rng.randint(len(tris))]
            if tt1==tt2 or len(set(tt1)&set(tt2))>=2:continue
            key=(t,)+tuple(sorted([tt1,tt2]))
            if key in usedkeys:continue
            usedkeys.add(key);conds.append((t,''.join(tt1),''.join(tt2)))
        elif t=='areasum':
            tris=[''.join(x) for x in combinations(V,3)]
            ss=list(rng.choice(len(tris),size=4,replace=False));ss=[tris[int(x)] for x in ss]
            if len(set(''.join(ss)))<min(n,5):continue
            key=(t,)+tuple(ss)
            if key in usedkeys:continue
            usedkeys.add(key);conds.append(key)
        elif t in ('ang','ang2'):
            t1=triples[rng.randint(len(triples))];t2=triples[rng.randint(len(triples))]
            if t1==t2: continue
            # reject direct same-chord angle equalities: disguised concyclicity input
            def chord(t): return ''.join(sorted(t[0]+t[2]))
            if chord(t1)==chord(t2): continue
            # reject direct alternate-angle parallel/isosceles encodings: both angles use
            # the segment joining their vertices as a ray. These make one-line angle chases.
            u,v=t1[1],t2[1]
            if u!=v:
                uv=canonical_seg(u,v)
                rr1=[canonical_seg(t1[1],t1[0]),canonical_seg(t1[1],t1[2])]
                rr2=[canonical_seg(t2[1],t2[0]),canonical_seg(t2[1],t2[2])]
                if uv in rr1 and uv in rr2: continue
            # reject explicit two-equal-angles-in-one-triangle inputs (direct isosceles encoding)
            if len(set(t1+t2))==3 and u!=v: continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in usedkeys: continue
            usedkeys.add(key);conds.append((t,t1,t2))
        elif t=='ptol':
            ss=[str(segs[int(x)]) for x in rng.choice(len(segs),size=6,replace=False)]
            if classical_ptolemy_pattern(ss,n):continue
            key=(t,)+tuple(ss)
            if key in usedkeys:continue
            usedkeys.add(key);conds.append(key)
        elif t=='prod3':
            ss=[str(segs[int(x)]) for x in rng.choice(len(segs),size=6,replace=False)]
            # exact alternating cyclic-hexagon Ceva pattern is a known one-step theorem; reject it
            if n==6 and tuple(ss) in [('AB','CD','EF','BC','DE','FA'),('BC','DE','FA','AB','CD','EF')]:continue
            key=(t,)+tuple(ss)
            if key in usedkeys:continue
            usedkeys.add(key);conds.append(key)
        else:
            ss=[str(segs[int(x)]) for x in rng.choice(len(segs),size=4,replace=False)]
            s1,s2,s3,s4=ss
            key=(t,s1,s2,s3,s4)
            conds.append(key)
    if len(conds)==k:
        used_vertices=set()
        for c in conds:
            for x in c[1:]:
                if isinstance(x,str): used_vertices.update(x)
        if len(used_vertices)<n: return None
        if angle_fan_decoys(conds,n): return None
        if forced_isosceles_trapezoids(conds,n): return None
    return conds if len(conds)==k else None

def prodkey4(s1,s2,s3,s4):
    a=tuple(sorted([s1,s2]));b=tuple(sorted([s3,s4]))
    return tuple(sorted([a,b]))

def canon_products(prodkeys,inputkeys):
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:
            if rb<ra: parent[ra]=rb
            else: parent[rb]=ra
    for kk in inputkeys:
        if kk[0]=='eq': union(kk[1],kk[2])
    def cs(s): return find(s)
    out=set()
    for key in prodkeys:
        p1,p2=key
        q1=tuple(sorted([cs(p1[0]),cs(p1[1])]))
        q2=tuple(sorted([cs(p2[0]),cs(p2[1])]))
        out.add(tuple(sorted([q1,q2])))
    return out

def vertex_product_relations(P,n,inputprodkeys,inputkeys=None):
    V=VALL[:n]
    segs=[''.join(x) for x in combinations(V,2)]
    L={s:np.linalg.norm(P[V.index(s[0])]-P[V.index(s[1])]) for s in segs}
    pairkeys=[]
    for s1,s2 in combinations(segs,2): pairkeys.append(tuple(sorted([s1,s2])))
    out=set()
    for p1,p2 in combinations(pairkeys,2):
        # skip shared-factor cancellation trivialities
        if set(p1)&set(p2): continue
        key=tuple(sorted([p1,p2]))
        ckey=key
        if inputkeys is not None:
            ck=canon_products({key},inputkeys)
            # tautological product after equality-class substitution (both sides collapse identically)
            if ck and next(iter(ck))[0]==next(iter(ck))[1]:
                continue
            if ck<=inputprodkeys:
                continue
        if key in inputprodkeys: continue
        val=L[p1[0]]*L[p1[1]]-L[p2[0]]*L[p2[1]]
        if abs(val)<1e-9:
            out.add(('vprod',p1,p2))
    return out


def aa_similarity_maps(conds,n):
    """Direct AA similarities encoded by two input angle equalities between two vertex triangles."""
    V=VALL[:n]
    verts=list(combinations(V,3))
    angs=[c for c in conds if c[0]=='ang']
    out=[]
    def angle_in_tri(T,v):
        oo=[x for x in T if x!=v]
        return canonical_angle(oo[0]+v+oo[1])
    for T1,T2 in combinations(verts,2):
        for flip in (False,True):
            cons={};used=set();bad=False
            for ca in angs:
                a,b=(ca[2],ca[1]) if flip else (ca[1],ca[2])
                if set(a)==set(T1) and set(b)==set(T2):
                    u,v=a[1],b[1]
                    if u in cons and cons[u]!=v:bad=True
                    if v in used and cons.get(u)!=v:bad=True
                    cons[u]=v;used.add(v)
            if bad or len(cons)<2:continue
            missd=[x for x in T1 if x not in cons];missr=[x for x in T2 if x not in used]
            if len(missd)==1 and len(missr)==1:
                cons[missd[0]]=missr[0]
            elif len(cons)<3:
                continue
            if len(set(cons.values()))<3:continue
            out.append((tuple(T1),tuple(T2),cons))
    return out

def vprod_similarity_trivial(hit,simaps):
    if hit[0]!='vprod':return False
    def sk(a,b):return tuple(sorted([a,b]))
    hp=sorted([sk(hit[1][0],hit[1][1]),sk(hit[2][0],hit[2][1])])
    for T1,T2,mp in simaps:
        sides1=[''.join(sorted(x)) for x in combinations(T1,2)]
        for x,y in combinations(sides1,2):
            def mapped(s):
                a,b=s[0],s[1]
                if a not in mp or b not in mp:return None
                return canonical_seg(mp[a],mp[b])
            mx,my=mapped(x),mapped(y)
            if mx is None or my is None:continue
            need=sorted([sk(x,my),sk(y,mx)])
            if hp==need:return True
    return False

def cyc_quad_anglekeys_gpu(quad):
    """Unoriented same-chord angle equalities in a cyclically ordered quadruple.
    Only side chords force equality; diagonal-chord angles are supplementary in convex position."""
    q=list(quad);out=set()
    for i in range(4):
        a,b=q[i],q[(i+1)%4]
        oth=[x for x in q if x not in (a,b)]
        aa=canonical_angle(a+oth[0]+b);bb=canonical_angle(a+oth[1]+b)
        if aa!=bb:out.add(tuple(sorted([aa,bb])))
    return out


def input_keys_and_filters(conds,n,skip_centers=frozenset()):
    inputkeys=set()
    inputanglekeys=set()  # bare sorted angle-pair keys, including trivial transitive consequences
    for c in conds:
        if c[0] in ('eq','para','perp'):
            inputkeys.add((c[0],)+tuple(sorted([c[1],c[2]])))
    simple=[c for c in conds if c[0] in ('eq','para','perp')]
    ip,ipe,ppclosure=implication_closure(simple)
    for key in ip: inputkeys.add(('para',)+key)
    for key in ipe: inputkeys.add(('perp',)+key)
    allsegs=[''.join(x) for x in combinations(VALL[:n],2)]
    perpinputs=[c for c in simple if c[0]=='perp']
    for si,sj in combinations(allsegs,2):
        if set(si)&set(sj): continue
        if perp_linearly_trivial(perpinputs,(si,sj),n):
            inputkeys.add(('perp',)+tuple(sorted([si,sj])))

    # equality classes, including perpendicular-bisector transfer
    eqpairs=[tuple(sorted([c[1],c[2]])) for c in simple if c[0]=='eq']
    eqpairs += list(implied_eqs_bisector(simple,ipe))
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    for a,b in eqpairs: union(a,b)
    eqclasses=[]
    for c in simple:
        if c[0]=='eq':
            s1,s2=c[1],c[2]
            merged=[]
            for cls in eqclasses:
                if s1 in cls or s2 in cls: merged.append(cls)
            if not merged: eqclasses.append({s1,s2})
            else:
                merged[0].add(s1);merged[0].add(s2)
                for extra in merged[1:]:
                    merged[0]|=extra;eqclasses.remove(extra)
    for ek in implied_eqs_bisector(simple,ipe):
        inputkeys.add(('eq',)+ek)

    # product cancellation: if a factor is the same/equal on both sides, remaining factors are trivially equal
    def same_seg(x,y): return find(x)==find(y) or x==y
    for c in conds:
        if c[0]!='prod': continue
        left=[c[1],c[2]];right=[c[3],c[4]]
        for i,x in enumerate(left):
            for j,y in enumerate(right):
                if same_seg(x,y):
                    rem1=left[1-i];rem2=right[1-j]
                    inputkeys.add(('eq',)+tuple(sorted([rem1,rem2])))
                    union(rem1,rem2)

    # angle equality input equivalence classes
    aparent={}
    def afind(x):
        aparent.setdefault(x,x)
        while aparent[x]!=x:
            aparent[x]=aparent[aparent[x]];x=aparent[x]
        return x
    def aunion(a,b):
        ra,rb=afind(a),afind(b)
        if ra!=rb: aparent[ra]=rb
    halfgroups={}
    for c in conds:
        if c[0]=='ang': aunion(c[1],c[2])
        elif c[0]=='ang2':halfgroups.setdefault(c[2],[]).append(c[1])
    for zz in halfgroups.values():
        for x,y in combinations(zz,2):aunion(x,y)
    V=VALL[:n]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c0 in combinations(others,2): triples.append(canonical_angle(a+b+c0))
    triples=sorted(set(triples))
    for t1,t2 in combinations(triples,2):
        if afind(t1)==afind(t2):
            inputanglekeys.add(tuple(sorted([t1,t2])))

    # direct AA similarity consequences: two input angle equalities between two triangles
    # make the third corresponding angle equality input-trivial as well
    def angle_in_tri0(T,v):
        oo=[x for x in T if x!=v]
        return canonical_angle(oo[0]+v+oo[1])
    for T1,T2,mp in aa_similarity_maps(conds,n):
        for u in T1:
            if u in mp:
                inputanglekeys.add(tuple(sorted([angle_in_tri0(T1,u),angle_in_tri0(T2,mp[u])])))

    # hidden-similarity triviality: angle-at-center plus adjacent-side ratio means the
    # two triangles are similar, so their corresponding base angles are trivially equal
    for ca in [c for c in conds if c[0]=='ang']:
        v=ca[1][1]
        if ca[2][1]!=v: continue
        a,b=ca[1][0],ca[1][2]; c0,d=ca[2][0],ca[2][2]
        va,vb,vc,vd=[canonical_seg(v,x) for x in (a,b,c0,d)]
        for cp in [c for c in conds if c[0]=='prod']:
            fac=[cp[1],cp[2],cp[3],cp[4]]
            if ((fac[0]==va and fac[1]==vd and fac[2]==vb and fac[3]==vc) or
                (fac[0]==vb and fac[1]==vc and fac[2]==va and fac[3]==vd) or
                (fac[2]==va and fac[3]==vd and fac[0]==vb and fac[1]==vc)):
                aa1=canonical_angle(v+a+b); aa2=canonical_angle(v+c0+d)
                bb1=canonical_angle(v+b+a); bb2=canonical_angle(v+d+c0)
                inputanglekeys.add(tuple(sorted([aa1,aa2])))
                inputanglekeys.add(tuple(sorted([bb1,bb2])))

    # general SAS-similarity triviality: an input angle equality plus an input product
    # equality of the including sides makes two vertex triangles similar. Register the
    # other corresponding angle equalities before transport/converse propagation.
    def sidekey2(a,b): return tuple(sorted([a,b]))
    def prod_sides(cp): return sorted([sidekey2(cp[1],cp[2]),sidekey2(cp[3],cp[4])])
    def angle_at3(tr,idx):
        v=tr[idx];oo=[tr[(idx+1)%3],tr[(idx+2)%3]]
        return canonical_angle(oo[0]+v+oo[1])
    for ca in [c for c in conds if c[0]=='ang']:
        t1,t2=ca[1],ca[2]
        x,y=canonical_seg(t1[1],t1[0]),canonical_seg(t1[1],t1[2])
        u,vv=canonical_seg(t2[1],t2[0]),canonical_seg(t2[1],t2[2])
        for cp in [c for c in conds if c[0]=='prod']:
            ps=prod_sides(cp)
            # case 1: x/u = y/v, equivalently x*v = y*u
            if ps==sorted([sidekey2(x,vv),sidekey2(y,u)]):
                tr1=(t1[0],t1[1],t1[2]);tr2=(t2[0],t2[1],t2[2])
            # case 2: x/v = y/u, equivalently x*u = y*v
            elif ps==sorted([sidekey2(x,u),sidekey2(y,vv)]):
                tr1=(t1[0],t1[1],t1[2]);tr2=(t2[2],t2[1],t2[0])
            else:
                continue
            for idx in (0,2):
                inputanglekeys.add(tuple(sorted([angle_at3(tr1,idx),angle_at3(tr2,idx)])))

    # isosceles-axis triviality in a convex polygon: if AB=BC and a diagonal/ray BX
    # bisects the internal apex angle ABC, then BX is the symmetry axis. Hence XA=XC
    # and BX⊥AC are input-trivial.
    for ekk in [kk for kk in inputkeys if kk[0]=='eq']:
        s1,s2=ekk[1],ekk[2]
        common=set(s1)&set(s2)
        if len(common)!=1:continue
        apex=list(common)[0]
        a=[x for x in s1 if x!=apex][0];c0=[x for x in s2 if x!=apex][0]
        for ca in [c for c in conds if c[0]=='ang']:
            for t1,t2 in [(ca[1],ca[2]),(ca[2],ca[1])]:
                if t1[1]!=apex or t2[1]!=apex:continue
                e1=[t1[0],t1[2]];e2=[t2[0],t2[2]]
                if a not in e1 or c0 not in e2:continue
                xx=(set(e1)&set(e2))
                if len(xx)!=1:continue
                x=list(xx)[0]
                inputkeys.add(('eq',)+tuple(sorted([canonical_seg(x,a),canonical_seg(x,c0)])))
                inputkeys.add(('perp',)+tuple(sorted([canonical_seg(apex,x),canonical_seg(a,c0)])))

    # base-angle triviality: equal segments sharing an apex force equal opposite base angles
    eqsegs=sorted(parent.keys())
    for s1,s2 in combinations(eqsegs,2):
        if not same_seg(s1,s2): continue
        common=set(s1)&set(s2)
        if len(common)!=1: continue
        apex=list(common)[0]
        u=[x for x in s1 if x!=apex][0]
        w=[x for x in s2 if x!=apex][0]
        angu=canonical_angle(apex+u+w)   # at u: apex-u-w
        angw=canonical_angle(apex+w+u)   # at w: apex-w-u
        inputanglekeys.add(tuple(sorted([angu,angw])))

    # parallel/perpendicular angle transport: if corresponding rays are both parallel or both perpendicular,
    # the angle equality is a trivial congruence of transported angles
    para_rel=set(tuple(sorted([c[1],c[2]])) for c in simple if c[0]=='para')|set(ip)
    perp_rel=set(tuple(sorted([c[1],c[2]])) for c in simple if c[0]=='perp')|set(ipe)
    def rel_eq(x,y,rel):
        return x==y or tuple(sorted([x,y])) in rel
    def rays(t):
        return [canonical_seg(t[1],t[0]),canonical_seg(t[1],t[2])]
    for t1,t2 in combinations(triples,2):
        r1,r2=rays(t1);r3,r4=rays(t2)
        for x,y in [( (r1,r2),(r3,r4) ),( (r1,r2),(r4,r3) )]:
            aa,bb=x;cc,dd=y
            if ((rel_eq(aa,cc,para_rel) and rel_eq(bb,dd,para_rel)) or
                (rel_eq(aa,cc,perp_rel) and rel_eq(bb,dd,perp_rel))):
                inputanglekeys.add(tuple(sorted([t1,t2])))
    # angle-addition triviality at one vertex of a convex polygon: in ray order w,x,y,z,
    # equality of end angles wx = yz is the same one-step fact as equality of shifted sums wy = xz
    Vseq=list(V)
    changed=True
    while changed:
        changed=False
        for t1,t2 in list(inputanglekeys):
            v=t1[1]
            if t2[1]!=v: continue
            ep=set([t1[0],t1[2],t2[0],t2[2]])
            if len(ep)!=4: continue
            vi=Vseq.index(v)
            others=[Vseq[(vi+1+q)%n] for q in range(n-1)]
            # true circular ray order around v in a convex polygon; reversal gives the same adjacency algebra
            pos={x:i for i,x in enumerate(others)}
            arr=sorted(ep,key=lambda x:pos[x])
            w,x,y,z=arr
            pairset={frozenset([t1[0],t1[2]]),frozenset([t2[0],t2[2]])}
            small={frozenset([w,x]),frozenset([y,z])}
            shifted={frozenset([w,y]),frozenset([x,z])}
            if pairset==small or pairset==shifted:
                def make_angle(p,q):
                    return canonical_angle(p+v+q)
                for pairs in (small,shifted):
                    aa,bb=sorted(pairs,key=lambda q:(pos[list(q)[0]],pos[list(q)[1]]))
                    # construct both angles in this pairing
                    pp=list(aa);qq=list(bb)
                    a1=make_angle(pp[0],pp[1]);a2=make_angle(qq[0],qq[1])
                    key=tuple(sorted([a1,a2]))
                    if key not in inputanglekeys:
                        inputanglekeys.add(key);changed=True
    # rigorous linear fan-angle addition closure at hull vertices
    for t1,t2 in combinations(triples,2):
        key=tuple(sorted([t1,t2]))
        if key not in inputanglekeys and fan_angle_linear_trivial(conds,t1,t2,n,skip_centers):
            inputanglekeys.add(key)
    # transitive closure over every trivial/input angle-equality relation collected above
    gp={}
    def gfind(x):
        gp.setdefault(x,x)
        while gp[x]!=x:
            gp[x]=gp[gp[x]];x=gp[x]
        return x
    def gunion(a,b):
        ra,rb=gfind(a),gfind(b)
        if ra!=rb: gp[ra]=rb
    for t1,t2 in list(inputanglekeys): gunion(t1,t2)
    for t1,t2 in combinations(triples,2):
        if gfind(t1)==gfind(t2): inputanglekeys.add(tuple(sorted([t1,t2])))
    # converse isosceles triviality: two trivially equal angles in the same triangle force
    # equality of the opposite sides
    for t1,t2 in list(inputanglekeys):
        u,v=t1[1],t2[1]
        if u==v: continue
        verts=sorted(set(t1+t2))
        if len(verts)!=3: continue
        # opposite side of an angle is the segment joining its two non-vertex endpoints
        side1=canonical_seg(t1[0],t1[2]);side2=canonical_seg(t2[0],t2[2])
        inputkeys.add(('eq',)+tuple(sorted([side1,side2])))

    # fixedpoint propagation: converse-angle parallelism can itself transport other angles.
    # Repeat the small transport/converse closure a few times; the graphs are tiny.
    for _round in range(4):
        before=len(inputanglekeys)
        para_rel2=set(para_rel)
        perp_rel2=set(perp_rel)
        for kk in inputkeys:
            if kk[0]=='para': para_rel2.add(tuple(sorted([kk[1],kk[2]])))
            elif kk[0]=='perp': perp_rel2.add(tuple(sorted([kk[1],kk[2]])))
        for t1,t2 in combinations(triples,2):
            if tuple(sorted([t1,t2])) in inputanglekeys: continue
            r1,r2=rays(t1);r3,r4=rays(t2)
            for x,y in [((r1,r2),(r3,r4)),((r1,r2),(r4,r3))]:
                aa,bb=x;cc,dd=y
                if ((rel_eq(aa,cc,para_rel2) and rel_eq(bb,dd,para_rel2)) or
                    (rel_eq(aa,cc,perp_rel2) and rel_eq(bb,dd,perp_rel2))):
                    inputanglekeys.add(tuple(sorted([t1,t2])))
        # transitive closure
        gp={}
        def gfind2(x):
            gp.setdefault(x,x)
            while gp[x]!=x:
                gp[x]=gp[gp[x]];x=gp[x]
            return x
        def gunion2(a,b):
            ra,rb=gfind2(a),gfind2(b)
            if ra!=rb: gp[ra]=rb
        for t1,t2 in list(inputanglekeys): gunion2(t1,t2)
        for t1,t2 in combinations(triples,2):
            if gfind2(t1)==gfind2(t2): inputanglekeys.add(tuple(sorted([t1,t2])))
        if len(inputanglekeys)==before: break

    trivialquads=set()
    def chord_of(t): return ''.join(sorted(t[0]+t[2]))
    for t1,t2 in inputanglekeys:
        if chord_of(t1)==chord_of(t2):
            verts=sorted(set(t1+t2))
            if len(verts)==4: trivialquads.add(''.join(verts))
    # final equality classes include converse-isosceles and other inferred equalities
    eqclasses=[]
    for kk in inputkeys:
        if kk[0]!='eq': continue
        s1,s2=kk[1],kk[2]
        merged=[]
        for cls in eqclasses:
            if s1 in cls or s2 in cls: merged.append(cls)
        if not merged: eqclasses.append({s1,s2})
        else:
            merged[0].add(s1);merged[0].add(s2)
            for extra in merged[1:]:
                merged[0]|=extra;eqclasses.remove(extra)
    return inputkeys,inputanglekeys,eqclasses,trivialquads



def sum_difference_collapse(conds,vhits,eqclasses):
    """A sum input X+Z=Y+W is a shallow forced-sign collapse when it decomposes into two individually forced equalities."""
    def same(a,b):
        aa=tuple(sorted(a)) if isinstance(a,(list,tuple)) else a
        if aa==b:return True
        for cl in eqclasses:
            if aa in cl and b in cl:return True
        return False
    have={(h[1],h[2]) for h in vhits if h[0]=='veq'}|{(h[2],h[1]) for h in vhits if h[0]=='veq'}
    for c in conds:
        if c[0]!='sum':continue
        s1,s2,s3,s4=c[1:]
        for p,q in [((s1,s3),(s2,s4)),((s1,s4),(s2,s3))]:
            def forced(pr):
                a,b=pr
                if a==b or (a,b) in have:return True
                for cl in eqclasses:
                    if a in cl and b in cl:return True
                return False
            if forced(p) and forced(q):return True
    return False

def circumcenter_vertex_coincidences(eqclasses,n):
    """OXYZ coincides with an existing polygon vertex V when input-trivial equal lengths make V equidistant from X,Y,Z."""
    V=VALL[:n];out={}
    def clsfind(seg):
        for k,cl in enumerate(eqclasses):
            if seg in cl:return k
        return None
    for tri in combinations(range(n),3):
        tn='O'+''.join(V[q] for q in tri)
        for iv in range(n):
            if iv in tri:continue
            ids=[]
            for j in tri:
                ids.append(clsfind(canonical_seg(V[iv],V[j])))
            if ids[0] is not None and ids[0]==ids[1]==ids[2]:out[tn]=V[iv]
    return out

def hit_uses_center_coincidence(hit,cmap):
    if not cmap:return False
    ss=str(hit)
    return any(k in ss for k in cmap)

def isosceles_x_map(inputanglekeys):
    """Map X-object names to base segments when a trivial angle equality makes X the apex of an isosceles triangle."""
    out={}
    def raysegs(t): return [canonical_seg(t[1],t[0]),canonical_seg(t[1],t[2])]
    for t1,t2 in inputanglekeys:
        u,v=t1[1],t2[1]
        if u==v: continue
        uv=canonical_seg(u,v)
        r1=raysegs(t1);r2=raysegs(t2)
        if uv not in r1 or uv not in r2: continue
        s1=r1[0] if r1[1]==uv else r1[1]
        s2=r2[0] if r2[1]==uv else r2[1]
        out['X'+s1+s2]=uv
        out['X'+s2+s1]=uv
    return out

def parse_xobject(name):
    if not name.startswith('X') or len(name)<5: return None
    z=name[1:]
    return [z[:2],z[2:]]


def veq_sum_trivial(hit,conds,eqclasses):
    """Detect length equalities obtained by cancelling input equal lengths in a sum condition."""
    if hit[0]!='veq': return False
    def clsid(s):
        for k,cl in enumerate(eqclasses):
            if s in cl: return k
        return -1 if s=='__never__' else 100+ord(s[0])*10+ord(s[1])
    h1,h2=clsid(hit[1]),clsid(hit[2])
    from collections import Counter
    for c in conds:
        if c[0]!='sum': continue
        L=Counter([clsid(c[1]),clsid(c[2])]);R=Counter([clsid(c[3]),clsid(c[4])])
        for x in list(L):
            m=min(L[x],R[x])
            L[x]-=m;R[x]-=m
            if L[x]==0: del L[x]
            if R[x]==0: del R[x]
        if sum(L.values())==1 and sum(R.values())==1:
            a=list(L)[0];b=list(R)[0]
            if {a,b}=={h1,h2}: return True
    return False

def input_implies_area_equality(conds,x,y):
    parent={}
    def find(z):
        parent.setdefault(z,z)
        while parent[z]!=z:
            parent[z]=parent[parent[z]];z=parent[z]
        return z
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[ra]=rb
    for c in conds:
        if c[0]=='area':union(''.join(sorted(c[1])),''.join(sorted(c[2])))
    return find(''.join(sorted(x)))==find(''.join(sorted(y))) and ''.join(sorted(x)) in parent


def _eqparent(conds,n):
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    parent={s:s for s in segs}
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[rb]=ra
    for c in conds:
        if c[0]=='eq' and c[1] in parent and c[2] in parent:union(canonical_seg(*c[1]),canonical_seg(*c[2]))
    return parent,find

def equal_side_chain_trivial(conds,n):
    """Three consecutive polygon sides forced into one metric equality class. Such chains put
    vertices on perpendicular bisectors of adjacent diagonals and turn most circumcenter,
    product, and single-angle conclusions into two-line symmetry artifacts."""
    try:
        _,aug=implied_equalities_metric(conds,n)
    except Exception:
        aug=conds
    parent,find=_eqparent(aug,n)
    V=VALL[:n];sides=[canonical_seg(V[i],V[(i+1)%n]) for i in range(n)]
    for i in range(n):
        cls={find(sides[(i+q)%n]) for q in range(3)}
        if len(cls)==1:return True
    return False


def equichain_product_trivial(conds,n):
    """Pentagonal four-link equilateral chain plus the matching endgap=product-of-diagonals
    condition collapses by one spiral-similarity construction and reflection across the
    middle diagonal (supervisor kill of g6w90-f71). Only reject the exact pentagon shape:
    in hexagons an extra vertex may couple nontrivially."""
    if n!=5:return False
    try:
        _,conds=implied_equalities_metric(conds,n)
    except Exception:
        pass
    parent,find=_eqparent(conds,n)
    classes={}
    for sg in parent:
        classes.setdefault(find(sg),[]).append(sg)
    V=VALL[:n]
    def prod_sides(c):
        if c[0]!='prod':return None
        try:ss=[canonical_seg(*c[i]) for i in range(1,5)]
        except Exception:return None
        return [frozenset(ss[:2]),frozenset(ss[2:])]
    for cls in classes.values():
        adj={v:set() for v in V}
        for sg in cls:
            a,b=sg[0],sg[1];adj[a].add(b);adj[b].add(a)
        paths=[]
        def dfs(path):
            if len(path)==5:
                paths.append(tuple(path));return
            for w in adj[path[-1]]:
                if w not in path:dfs(path+[w])
        for st in V:dfs([st])
        for x in paths:
            endg=canonical_seg(x[4],x[0]);diag1=canonical_seg(x[1],x[3]);diag2=canonical_seg(x[2],x[0])
            links={canonical_seg(x[i],x[i+1]) for i in range(4)}
            for c in conds:
                sides=prod_sides(c)
                if not sides:continue
                for a,b in [sides,sides[::-1]]:
                    if len(a)==2 and len(b)==2 and endg in a and len(a-{endg})==1 and next(iter(a-{endg})) in links and b==frozenset([diag1,diag2]):
                        return True
    return False


def circumcenter_chord_collinearity_trivial(hit):
    """Circumcenters of triangles sharing a common chord all lie on its perpendicular bisector."""
    if hit[0]!='coll3' or len(hit)!=4:return False
    sets=[]
    for nm in hit[1:]:
        if not (isinstance(nm,str) and nm.startswith('O')):return False
        sets.append(set(nm[1:]))
    return len(sets[0]&sets[1]&sets[2])>=2


def circumcenter_pencil_trivial(conds,hit,n):
    """Concurrence of the perpendicular bisectors of the three sides of one triangle is its
    circumcenter. Detect this when input equalities make perpendicular-through-point lines
    (or an isosceles angle bisector) into those perpendicular bisectors."""
    if hit[0]!='pencil':return False
    names=hit[1].split(',')
    if len(names)!=3:return False
    parent,find=_eqparent(conds,n)
    def eq(s1,s2):return find(canonical_seg(*s1))==find(canonical_seg(*s2))
    bisected=[]
    V=VALL[:n]
    for nm in names:
        side=None
        if len(nm)>=4 and nm[0]=='p':
            x=nm[1];yz=nm[2:4]
            if x in V and len(yz)==2 and all(q in V for q in yz):
                y,z=yz[0],yz[1]
                if eq(x+y,x+z):side=canonical_seg(y,z)
        elif len(nm)==2 and nm[0]=='g':
            v=nm[1]
            if v in V:
                i=V.index(v);u=V[(i-1)%n];w=V[(i+1)%n]
                if eq(v+u,v+w):side=canonical_seg(u,w)
        if side is None:return False
        bisected.append(side)
    if len(set(bisected))!=3:return False
    verts=set(''.join(bisected))
    if len(verts)!=3:return False
    need={canonical_seg(*x) for x in combinations(sorted(verts),2)}
    return set(bisected)==need


def linecoin_bisector_input(hit,conds):
    """A segment named as coincident with an internal bisector when an ang2 input says exactly that."""
    if hit[0]!='linecoin':return False
    parts=hit[1].split(',')
    gs=[x[1] for x in parts if len(x)==2 and x[0]=='g']
    segs=[x for x in parts if len(x)==2 and x[0]!='g']
    for v in gs:
        for sg in segs:
            if v not in sg:continue
            other=sg.replace(v,'')
            for c in conds:
                if c[0]!='ang2':continue
                big,small=c[1],c[2]
                if len(big)!=3 or len(small)!=3 or big[1]!=v or small[1]!=v:continue
                if other not in small[0]+small[2]:continue
                shared=[r for r in (big[0],big[2]) if r in (small[0],small[2])]
                if len(shared)==1:return True
    return False


def area_product_angle_trivial(conds,hit):
    """Equal areas plus equality of the enclosing side-products immediately gives equal included angles."""
    if hit[0]!='vang':return False
    x,y=hit[1],hit[2]
    need1=(canonical_seg(x[0],x[1]),canonical_seg(x[1],x[2]))
    need2=(canonical_seg(y[0],y[1]),canonical_seg(y[1],y[2]))
    for ca in conds:
        if ca[0]!='area':continue
        t1,t2=ca[1],ca[2]
        for xx,yy,tt1,tt2 in [(x,y,t1,t2),(y,x,t1,t2),(x,y,t2,t1),(y,x,t2,t1)]:
            if set(xx)!=set(tt1) or set(yy)!=set(tt2):continue
            n1=(canonical_seg(xx[0],xx[1]),canonical_seg(xx[1],xx[2]))
            n2=(canonical_seg(yy[0],yy[1]),canonical_seg(yy[1],yy[2]))
            for cp in conds:
                if cp[0]!='prod':continue
                left=set([canonical_seg(*cp[1]),canonical_seg(*cp[2])]);right=set([canonical_seg(*cp[3]),canonical_seg(*cp[4])])
                if left==set(n1) and right==set(n2):return True
    return False


def area_angle_product_trivial(conds,hit,n):
    """Direct sine-area collapse: if two input triangles have equal area and their included
    angles are input-equal, then the products of the enclosing side pairs are equal.
    Equality of side lengths is quotiented through explicit input equalities."""
    if hit[0]!='vprod':return False
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    parent={s:s for s in segs}
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[rb]=ra
    for c in conds:
        if c[0]=='eq' and c[1] in parent and c[2] in parent:union(canonical_seg(*c[1]),canonical_seg(*c[2]))
    def rep(s):return find(canonical_seg(*s))
    left={rep(hit[1][0]),rep(hit[1][1])};right={rep(hit[2][0]),rep(hit[2][1])}
    for ca in conds:
        if ca[0]!='area':continue
        trs=[]
        for tt in [ca[1],ca[2]]:
            verts=list(tt);opts=[]
            for v in verts:
                u,w=[x for x in verts if x!=v]
                opts.append((v,{rep(v+u),rep(v+w)},canonical_angle(u+v+w)))
            trs.append(opts)
        for v1,p1,a1 in trs[0]:
            for v2,p2,a2 in trs[1]:
                if {frozenset(p1),frozenset(p2)}=={frozenset(left),frozenset(right)}:
                    if input_implies_angle_equality(conds,a1,a2) or fan_angle_linear_trivial(conds,a1,a2,n):return True
    return False


def ang2_bisector_trivial(conds,hit):
    """If an input says one ray halves an angle at B, equality of the two bisector parts is tautological."""
    if hit[0]!='vang':return False
    x,y=hit[1],hit[2]
    for c in conds:
        if c[0]!='ang2':continue
        big,small=c[1],c[2]
        if len(big)!=3 or len(small)!=3 or big[1]!=small[1]:continue
        b=big[1]
        shared=[r for r in (big[0],big[2]) if r in (small[0],small[2])]
        if len(shared)!=1:continue
        a=shared[0]
        mid=(small[0]+small[2]).replace(a,'')
        outer=(big[0]+big[2]).replace(a,'')
        if not mid or not outer:continue
        pair=(canonical_angle(a+b+mid),canonical_angle(mid+b+outer))
        if tuple(sorted([x,y]))==tuple(sorted(pair)):return True
    return False


def chord_arc_relation(p,q,u,v,n):
    """For hull vertices in convex order, return 'same' or 'opposite' according to the arcs
    of chord uv containing p,q. Interior points are not handled."""
    V=VALL[:n]
    if len({p,q,u,v})<4 or any(x not in V for x in (p,q,u,v)):return None
    idx={x:V.index(x) for x in (p,q,u,v)}
    a,b=idx[u],idx[v]
    def on_forward(x):
        # positions strictly along circular order a -> b
        return (idx[x]-a)%n < (b-a)%n and idx[x]!=a
    fp=on_forward(p);fq=on_forward(q)
    return 'same' if fp==fq else 'opposite'

def isosceles_half_supplement_pairs(conds,n):
    """Infer supplementary angle pairs from an isosceles triangle: apex angle plus twice a
    base angle is 180. Detect when an input angle equals the apex and an input half-angle
    condition makes another angle twice a base angle."""
    V=VALL[:n];out=set()
    # explicit equal sides xy=xz, apex x, base endpoints y,z
    for c in conds:
        if c[0]!='eq':continue
        s1,s2=canonical_seg(*c[1]),canonical_seg(*c[2])
        common=set(s1)&set(s2)
        if len(common)!=1:continue
        x=list(common)[0];y=(set(s1)-{x}).pop();z=(set(s2)-{x}).pop()
        apex=canonical_angle(y+x+z)
        base1=canonical_angle(x+y+z)  # at y
        base2=canonical_angle(x+z+y)  # at z
        for ca in conds:
            if ca[0]!='ang':continue
            for alpha in [ca[1],ca[2]]:
                other=ca[2] if alpha==ca[1] else ca[1]
                if not (input_implies_angle_equality(conds,alpha,apex) or fan_angle_linear_trivial(conds,alpha,apex,n)):continue
                # alpha is the apex angle (possibly transitively)
                if alpha!=apex and other!=apex:pass
                for cb in conds:
                    if cb[0]!='ang2':continue
                    big,small=cb[1],cb[2]
                    if input_implies_angle_equality(conds,small,base1) or input_implies_angle_equality(conds,small,base2) or fan_angle_linear_trivial(conds,small,base1,n) or fan_angle_linear_trivial(conds,small,base2,n):
                        out.add(tuple(sorted([alpha,big])))
    return out

def supplementary_chord_concyc_trivial(conds,hit,n):
    if hit[0]!='vconcyc4':return False
    for a1,a2 in isosceles_half_supplement_pairs(conds,n):
        if len(a1)!=3 or len(a2)!=3:continue
        chord1=''.join(sorted(a1[0]+a1[2]));chord2=''.join(sorted(a2[0]+a2[2]))
        if chord1!=chord2:continue
        u,v=chord1[0],chord1[1];p,q=a1[1],a2[1]
        if chord_arc_relation(p,q,u,v,n)=='opposite' and ''.join(sorted({u,v,p,q}))==hit[1]:return True
    return False


def input_implies_angle_equality(conds,x,y):
    """Transitive closure of plain angle equalities and shared half-angle inputs."""
    if x==y:return True
    parent={}
    def find(z):
        parent.setdefault(z,z)
        while parent[z]!=z:
            parent[z]=parent[parent[z]];z=parent[z]
        return z
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[ra]=rb
    for c in conds:
        if c[0]=='ang':union((c[1],1),(c[2],1))
        elif c[0]=='ang2':union((c[1],2),(c[2],1))  # second equals half of first
    # propagate: equal full angles have equal halves; equal halves have equal full angles
    changed=True
    while changed:
        changed=False
        angles={z[0] for z in parent}
        for a,b in combinations(sorted(angles),2):
            for wa,wb in [(1,1),(2,2)]:
                if find((a,wa))==find((b,wb)) and find((a,3-wa))!=find((b,3-wb)):
                    union((a,3-wa),(b,3-wb));changed=True
    return find((x,1))==find((y,1))


def angle_subtraction_trivial(conds,hit):
    """Detect one-line fan-angle subtraction: if angles (a,c)=(b,d) at one vertex
    are input, then endpoint-pair rearrangements like (a,b)=(c,d) are tautological."""
    if hit[0]!='vang':return False
    x,y=hit[1],hit[2]
    if len(x)!=3 or len(y)!=3 or x[1]!=y[1]:return False
    v=x[1]
    hp=[frozenset([x[0],x[2]]),frozenset([y[0],y[2]])]
    for c in conds:
        if c[0]!='ang':continue
        a,b=c[1],c[2]
        if len(a)!=3 or len(b)!=3 or a[1]!=v or b[1]!=v:continue
        ep=[frozenset([a[0],a[2]]),frozenset([b[0],b[2]])]
        allpts=list(set().union(*ep))
        if len(allpts)!=4:continue
        # Every nontrivial regrouping of the four endpoints into two pairs is just linear
        # addition/subtraction of the input fan angles.
        pts=sorted(allpts)
        from itertools import combinations,permutations
        pairsets=set()
        for p,q in combinations(pts,2):
            r=tuple(sorted(set(pts)-{p,q}))
            pairsets.add(tuple(sorted([frozenset([p,q]),frozenset(r)])))
        if tuple(sorted(hp)) in pairsets:return True
    return False


def forced_isosceles_trapezoids(conds,n):
    """Detect the two-line SAS collapse: equal opposite legs plus equal adjacent base angles
    force an isosceles trapezoid in an ordered vertex quadruple."""
    V=VALL[:n]
    inputkeys,inputanglekeys,eqclasses,trivialquads=input_keys_and_filters(conds,n)
    def same_eq(a,b):
        if a==b:return True
        return any(a in cl and b in cl for cl in eqclasses)
    out=[]
    for ii in range(n):
      for jj in range(ii+1,n):
       for kk in range(jj+1,n):
        for ll in range(kk+1,n):
            a,b,c,d=V[ii],V[jj],V[kk],V[ll]
            # ordered quadrilateral abcd: base ad, equal legs ab/cd
            ab=canonical_seg(a,b);cd=canonical_seg(c,d)
            if same_eq(ab,cd):
                x=canonical_angle(b+a+d);y=canonical_angle(a+d+c)
                if tuple(sorted([x,y])) in inputanglekeys:out.append((a+b+c+d,a+d,b+c))
            # base ac? symmetry with equal legs ab? no: second orientation equal sides bc/ad
            bc=canonical_seg(b,c);ad=canonical_seg(a,d)
            if same_eq(bc,ad):
                x=canonical_angle(a+b+c);y=canonical_angle(b+c+d)
                if tuple(sorted([x,y])) in inputanglekeys:out.append((a+b+c+d,b+c,a+d))
    return out


def concyc_angle_transfer_equiv(hit):
    """If opposite complete-quadrilateral intersections X,Y are concyclic with connector
    vertices p,q, this is exactly the equality of the two angles at p and q."""
    if hit[0]!='concyc' or len(hit)<3 or len(hit[2])!=2:return None
    objs=hit[1].split(',')
    if len(objs)!=2:return None
    xs=[parse_xobject(x) for x in objs]
    if any(x is None for x in xs):return None
    p,q=hit[2][0],hit[2][1]
    plines=[];qlines=[]
    for lines in xs:
        lp=[x for x in lines if p in x];lq=[x for x in lines if q in x]
        if len(lp)!=1 or len(lq)!=1:return None
        plines.append(lp[0]);qlines.append(lq[0])
    if len(set(plines))!=2 or len(set(qlines))!=2:return None
    def other(line,cent):
        z=line.replace(cent,'',1)
        return z[0] if z else None
    a=other(plines[0],p);b=other(plines[1],p);c=other(qlines[0],q);d=other(qlines[1],q)
    if not all([a,b,c,d]):return None
    return ('vang',canonical_angle(a+p+b),canonical_angle(c+q+d))


def object_hit_input_trivial(hit,xmap,inputanglekeys=None):
    """Filter incidences that merely restate X lying on the perpendicular bisector of the base."""
    typ=hit[0]
    if typ in ('perp','para'):
        objs=hit[1].split(',');seg=hit[2]
        for x in objs:
            if x in xmap and xmap[x]==seg:
                # line from X to any circumcenter of a triangle containing the base endpoints
                others=[o for o in objs if o!=x]
                for o in others:
                    if o.startswith('O') and all(ch in o[1:] for ch in seg): return True
    if typ=='coll3':
        objs=list(hit[1:])
        xs=[o for o in objs if o in xmap]
        for x in xs:
            uv=xmap[x]
            centers=[o for o in objs if o!=x and o.startswith('O') and all(ch in o[1:] for ch in uv)]
            if len(centers)>=2: return True
    if typ=='concyc':
        objs=hit[1].split(',');seg=hit[2]
        for x in objs:
            if x not in xmap: continue
            uv=xmap[x]
            # central-angle consequence: X and the circumcenter both lie on the perpendicular
            # bisector of the isosceles base; concyclicity with one base endpoint is a short angle chase
            for o in objs:
                if o!=x and o.startswith('O') and all(ch in o[1:] for ch in uv) and len(set(seg)&set(uv))>=1:
                    return True
        # complete-quadrilateral angle-chase tautology: if X=ab∩de, Y=bd∩ce and the base is BE,
        # concyclicity X,B,Y,E is equivalent to equality of ∠ABD and ∠CED. Filter whenever that
        # angle equality is already input/trivial.
        if inputanglekeys and len(objs)==2:
            x1,x2=objs;l1=parse_xobject(x1);l2=parse_xobject(x2)
            if l1 and l2 and len(seg)==2:
                u,v=seg[0],seg[1]
                for uu,vv in [(u,v),(v,u)]:
                    for i in range(2):
                        for j in range(2):
                            if uu not in l1[i] or uu not in l2[j]: continue
                            iv=1-i;jv=1-j
                            if vv not in l1[iv] or vv not in l2[jv]: continue
                            def other(line,p): return line[0] if line[1]==p else line[1]
                            a1=canonical_angle(other(l1[i],uu)+uu+other(l2[j],uu))
                            a2=canonical_angle(other(l1[iv],vv)+vv+other(l2[jv],vv))
                            if tuple(sorted([a1,a2])) in inputanglekeys: return True
    return False


def input_angle_bisector_perp_subs(inputkeys):
    """Map gV -> pVXY when VX=VY is input-trivial, so the perpendicular to XY through V
    is just the isosceles axis/angle bisector."""
    subs={}
    for kk in inputkeys:
        if kk[0]!='eq':continue
        s1,s2=kk[1],kk[2]
        common=set(s1)&set(s2)
        if len(common)!=1:continue
        v=list(common)[0]
        x=[q for q in s1 if q!=v][0];y=[q for q in s2 if q!=v][0]
        subs['g'+v]='p'+v+canonical_seg(x,y)
    return subs


def input_internal_bisector_lines(inputanglekeys,n):
    """Map gV -> canonical ray segment UV when input/trivial equal angles make UV an internal bisector."""
    V=VALL[:n];out={}
    for t1,t2 in inputanglekeys:
        v=t1[1]
        if t2[1]!=v:continue
        e1=[t1[0],t1[2]];e2=[t2[0],t2[2]]
        common=list(set(e1)&set(e2))
        if len(common)!=1:continue
        u=common[0]
        outer=[x for x in e1+e2 if x!=u]
        if len(outer)!=2:continue
        vi=V.index(v);neigh={V[(vi-1)%n],V[(vi+1)%n]}
        if set(outer)==neigh:
            out['g'+v]=canonical_seg(v,u)
    return out

def line_hit_input_trivial(hit,inputkeys,inputanglekeys=None,n=5):
    typ=hit[0]
    if typ not in ('linecoin','pencil'):return False
    names=hit[1].split(',')
    subs=input_angle_bisector_perp_subs(inputkeys)
    if inputanglekeys is not None:
        for kk,vv0 in input_internal_bisector_lines(inputanglekeys,n).items():
            subs.setdefault(kk,vv0)
    # Direct perpendicularity coincidences: if UV⊥ST is input-trivial, then UV is the
    # same line as the perpendicular to ST through U or V (and symmetrically).
    perpsubs={}
    for kk in inputkeys:
        if kk[0]!='perp':continue
        s1,s2=kk[1],kk[2]
        perpsubs.setdefault(s1,[])
        perpsubs.setdefault(s2,[])
        for v in s1:perpsubs[s1].append('p'+v+s2)
        for v in s2:perpsubs[s2].append('p'+v+s1)
    if typ=='linecoin':
        for g,pv in subs.items():
            if g in names and pv in names:return True
        for seg,alts in perpsubs.items():
            if seg in names and any(a in names for a in alts):return True
        return False
    # pencil: substitute trivially coincident isosceles/perpendicular lines and detect orthocenter triples
    import itertools
    choice=[]
    for x in names:
        opts=[x]
        if x in subs:opts.append(subs[x])
        if x in perpsubs:opts += perpsubs[x]
        choice.append(sorted(set(opts)))
    maxopts=1
    for o in choice:maxopts*=len(o)
    if maxopts>256:choice=[o[:2] for o in choice]
    allv=sorted(set(''.join(names))&set('ABCDEF'))
    for picks in itertools.product(*choice):
        st=set(picks)
        for tri in itertools.combinations(allv,3):
            x,y,z=tri
            xy=canonical_seg(x,y);yz=canonical_seg(y,z);xz=canonical_seg(x,z)
            if {'p'+x+yz,'p'+y+xz,'p'+z+xy}.issubset(st):return True
    return False


def orthology_product_rotation_trivial(hit,scanconds):
    """Orthology pencil artifact: for triangles UVW and UPQ sharing U, the perpendicular
    pencil is governed by UP·UV=UQ·UW. If an input product already supplies exactly the
    length factors after subtraction (UP·QV = UQ·PW), a single angle rotation kills it."""
    if hit[0]!='pencil':return False
    lines=set(str(hit[1]).split(','))
    verts=set(''.join(x[1:] for x in lines if x.startswith('p')))
    if len(lines)!=3:return False
    def segz(x):return ''.join(sorted(x))
    def monz(x,y):return tuple(sorted([segz(x),segz(y)]))
    prods={tuple(sorted([monz(c[1],c[2]),monz(c[3],c[4])])) for c in scanconds if c[0]=='prod'}
    for U,V,W,P,Q in permutations(sorted(verts),5):
        want={'p'+U+''.join(sorted(V+W)),'p'+P+''.join(sorted(U+V)),'p'+Q+''.join(sorted(U+W))}
        if lines!=want:continue
        # subtract UP·UQ: UP·(V-Q)=UQ·(W-P); or subtract UP·UW: UP·(V-W)=UW·(Q-P)
        if tuple(sorted([monz(U+P,Q+V),monz(U+Q,P+W)])) in prods:return True
        if tuple(sorted([monz(U+P,V+W),monz(U+W,P+Q)])) in prods:return True
    return False

def additive_product_linear_trivial(scanconds,hit,n):
    """Exact linear algebra in degree-two product monomials. If the target product or
    Ptolemy equality itself is a rational linear combination of input/product/Ptolemy
    equations, it is a direct substitution artifact."""
    if hit[0] not in ('vprod','vptol'):return False
    import sympy as sp
    def mon(a,b):return tuple(sorted([canonical_seg(*a),canonical_seg(*b)]))
    mons=set();raw=[]
    for c in scanconds:
        terms=[]
        if c[0]=='ptol':terms=[(1,c[1],c[2]),(1,c[3],c[4]),(-1,c[5],c[6])]
        elif c[0]=='prod':terms=[(1,c[1],c[2]),(-1,c[3],c[4])]
        else:continue
        row={}
        for sg,u,v in terms:
            m=mon(u,v);mons.add(m);row[m]=row.get(m,0)+sg
        raw.append(row)
    if not raw:return False
    if hit[0]=='vprod':terms=[(1,hit[1][0],hit[1][1]),(-1,hit[2][0],hit[2][1])]
    else:terms=[(1,hit[1][0],hit[1][1]),(1,hit[2][0],hit[2][1]),(-1,hit[3][0],hit[3][1])]
    trow={}
    for sg,u,v in terms:
        m=mon(u,v);mons.add(m);trow[m]=trow.get(m,0)+sg
    mons=sorted(mons)
    M=sp.Matrix([[r.get(m,0) for m in mons] for r in raw])
    vec=[trow.get(m,0) for m in mons]
    return M.rank()==M.vstack(M,sp.Matrix([vec])).rank()






def expected_cyclic_closure_gpu(basequads):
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

def dihedral_permutations(n):
    V=VALL[:n]
    for r in range(n):
        yield {V[i]:V[(i+r)%n] for i in range(n)}
    for r in range(n):
        yield {V[i]:V[(r-i)%n] for i in range(n)}

def _dihedral_remap_vertex_string(x,mp):
    if not isinstance(x,str) or not x or not all(('A'<=ch<='Z') for ch in x):return x
    return ''.join(mp.get(ch,ch) for ch in x)

def canonical_cond_signature(c):
    c=tuple(c)
    if c[0]=='cyc4':return ('cyc4',''.join(sorted(c[1])))
    if c[0]=='ang':return ('ang',)+tuple(sorted([canonical_angle(c[1]),canonical_angle(c[2])]))
    if c[0]=='prod':
        def _pm(x,y):return tuple(sorted([''.join(sorted(x)),''.join(sorted(y))]))
        return ('prod',tuple(sorted([_pm(c[1],c[2]),_pm(c[3],c[4])])))
    return tuple(str(x) for x in c)

def remap_condition(c,mp):
    c=list(c)
    if c[0] in ('ang','ang2') and len(c)>=3:
        return tuple([c[0]]+[canonical_angle(_dihedral_remap_vertex_string(str(x),mp)) for x in c[1:]])
    return tuple(_dihedral_remap_vertex_string(x,mp) if isinstance(x,str) else x for x in c)


def geometry_condition_signature(c):
    c=tuple(c)
    if c[0]=='cyc4':return ('cyc4',''.join(sorted(c[1])))
    if c[0]=='ang':return ('ang',)+tuple(sorted([canonical_angle(c[1]),canonical_angle(c[2])]))
    if c[0]=='ang2':return ('ang2',canonical_angle(c[1]),canonical_angle(c[2]))
    if c[0] in ('eq','perp','para'):
        return (c[0],)+tuple(sorted([''.join(sorted(x)) for x in c[1:3]]))
    if c[0]=='sum':return ('sum',tuple(sorted([tuple(sorted([''.join(sorted(c[1])),''.join(sorted(c[2]))])),tuple(sorted([''.join(sorted(c[3])),''.join(sorted(c[4]))]))])))
    if c[0]=='prod':
        def pm(x,y):return tuple(sorted([''.join(sorted(x)),''.join(sorted(y))]))
        return ('prod',tuple(sorted([pm(c[1],c[2]),pm(c[3],c[4])])))
    if c[0]=='prod3':return ('prod3',tuple(sorted([tuple(sorted(c[1:4])),tuple(sorted(c[4:7]))])))
    if c[0]=='ptol':return ('ptol',tuple(sorted([tuple(sorted([''.join(sorted(c[1])),''.join(sorted(c[2]))])),tuple(sorted([''.join(sorted(c[3])),''.join(sorted(c[4]))]))])),tuple(sorted([''.join(sorted(c[5])),''.join(sorted(c[6]))])))
    return tuple(str(x) for x in c)

def remap_geometry_condition(c,mp):
    c=list(c)
    if c[0] in ('ang','ang2'):
        return tuple([c[0]]+[canonical_angle(_dihedral_remap_vertex_string(str(x),mp)) for x in c[1:]])
    return tuple(_dihedral_remap_vertex_string(x,mp) if isinstance(x,str) else x for x in c)

def _hit_signature_for_symmetry(h):
    if h[0]=='vang':return ('ang',)+tuple(sorted([canonical_angle(h[1]),canonical_angle(h[2])]))
    if h[0]=='veq':return ('eq',)+tuple(sorted([''.join(sorted(h[1])),''.join(sorted(h[2]))]))
    if h[0]=='vprod':
        def pm(x,y):return tuple(sorted([''.join(sorted(x)),''.join(sorted(y))]))
        return ('prod',tuple(sorted([pm(h[1][0],h[1][1]),pm(h[2][0],h[2][1])])))
    return None

def remap_hit_for_symmetry(h,mp):
    def rv(x):return _dihedral_remap_vertex_string(str(x),mp)
    if h[0]=='vang':return ('vang',canonical_angle(rv(h[1])),canonical_angle(rv(h[2])))
    if h[0]=='veq':return ('veq',''.join(sorted(rv(h[1]))),''.join(sorted(rv(h[2]))))
    if h[0]=='vprod':
        def rp(pr):return tuple(''.join(sorted(rv(x))) for x in pr)
        return ('vprod',rp(h[1]),rp(h[2]))
    return h



def triangle_isosceles_side_equalities(anglekeys):
    """Infer equal opposite sides when two angles of the same triangle are equal."""
    out=set()
    for pair in anglekeys:
        if len(pair)!=2:continue
        a,b=pair;verts=set(a+b)
        if len(verts)!=3:continue
        va,vb=a[1],b[1]
        if va==vb:continue
        def opp(z):return ''.join(sorted(verts-{z}))
        out.add(tuple(sorted([opp(va),opp(vb)])))
    return out

def tangential_even_edge_equalities(conds,n):
    """Linear consequences of the alternating edge-sum identity in an even tangential polygon.
    If a sum/equality hypothesis on boundary edges differs from that universal identity
    by a single edge equality, expose the equality explicitly."""
    if n%2:return set()
    V=VALL[:n];edges=[''.join(sorted(V[i]+V[(i+1)%n])) for i in range(n)];ei={e:i for i,e in enumerate(edges)}
    base=np.zeros(n)
    for i in range(n):base[i]=1 if i%2==0 else -1
    rows=[]
    for c in conds:
        v=None
        if c[0]=='eq' and c[1] in ei and c[2] in ei:
            v=np.zeros(n);v[ei[c[1]]]+=1;v[ei[c[2]]]-=1
        elif c[0]=='sum' and all(x in ei for x in c[1:]):
            v=np.zeros(n)
            for x in c[1:3]:v[ei[x]]+=1
            for x in c[3:5]:v[ei[x]]-=1
        if v is not None and np.linalg.norm(v)>0:rows.append(v)
    out=set()
    # exact rational row-reduction of universal identity plus hypotheses
    import sympy as sp
    M=[list(map(int,base))]+[list(map(int,r)) for r in rows]
    R=sp.Matrix(M).rref()[0]
    piv=[]
    for rr in R.tolist():
        nz=[j for j,x in enumerate(rr) if x]
        if nz:
            v=np.array([float(x) for x in rr],float)
            if len(nz)==2:
                i,j=nz
                if abs(abs(v[i])-abs(v[j]))<1e-10:out.add(tuple(sorted([edges[i],edges[j]])))
    return out

def tangential_equal_adjacent_side_vertex_angles(conds,n):
    """In a tangential polygon, equal adjacent side lengths meeting at V force equal
    whole interior angles at the two opposite endpoints: the center is equidistant
    from those endpoints, and r = IV sin(angle(V)/2) at every vertex."""
    V=VALL[:n];pos={v:i for i,v in enumerate(V)}
    def edge(a,b):return (pos[a]-pos[b])%n in (1,n-1)
    def interior(v):return canonical_angle(V[(pos[v]-1)%n]+v+V[(pos[v]+1)%n])
    out=set()
    for c in conds:
        if c[0]!='eq':continue
        s1,s2=c[1],c[2]
        for v in set(s1)&set(s2):
            a=(set(s1)-{v}).pop();b=(set(s2)-{v}).pop()
            if edge(a,v) and edge(v,b):
                aa,bb=interior(a),interior(b)
                if aa!=bb:out.add(tuple(sorted([aa,bb])))
                # Triangle avb is isosceles. Subtracting its equal base angles
                # from the equal whole endpoint angles leaves the outer diagonal angles equal.
                ia=pos[a];ib=pos[b];iv=pos[v]
                if (ia+1)%n==iv and (iv+1)%n==ib:
                    prevu=V[(ia-1)%n];nextw=V[(ib+1)%n]
                    x=canonical_angle(prevu+a+b);y=canonical_angle(a+b+nextw)
                    if x!=y:out.add(tuple(sorted([x,y])))
    return out

def zigzag_incenter_vertex_equalities(anglefind,n):
    """Infer opposite vertex-angle equalities from a zigzag angle equality
    angle abc = angle bcd where ab and cd are sides of a tangential polygon.
    The intersection of those side lines forms an isosceles triangle with base bc;
    the incenter lies on the perpendicular bisector of bc, so IB=IC and the whole
    interior angles at b and c are equal."""
    V=VALL[:n];pos={v:i for i,v in enumerate(V)}
    angs=sorted({canonical_angle(''.join(x)) for x in permutations(V,3) if len(set(x))==3})
    def sideline(a,b):
        if a not in pos or b not in pos:return False
        d=(pos[a]-pos[b])%n
        return d in (1,n-1)
    out=set()
    for a1,a2 in combinations(angs,2):
        if anglefind(a1)!=anglefind(a2):continue
        b,c=a1[1],a2[1]
        if b==c:continue
        e1={a1[0],a1[2]};e2={a2[0],a2[2]}
        if c not in e1 or b not in e2:continue
        aa=(e1-{c}).pop();dd=(e2-{b}).pop()
        if not sideline(aa,b) or not sideline(c,dd):continue
        ib=V[(pos[b]-1)%n];jb=V[(pos[b]+1)%n]
        ic=V[(pos[c]-1)%n];jc=V[(pos[c]+1)%n]
        va=canonical_angle(ib+b+jb);vc=canonical_angle(ic+c+jc)
        if va!=vc:out.add(tuple(sorted([va,vc])))
    return out

def directed_angle_chase_trivial(inputconds,basequads,hit,n):
    """Linear algebra on line directions for pure angle-chase artifacts.
    Unoriented angle equalities are tested in both directed sign conventions (independently);
    this is deliberately strict: if either consistent sign assignment makes the target a
    finite integer combination of input/cyclic chord relations, we treat it as an angle chase."""
    if hit[0]!='vang':return False
    V=VALL[:n];lines=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(lines)}
    def rawvec(t):
        x,b,z=t[0],t[1],t[2]
        if len({x,b,z})<3:return None
        v=[0]*len(lines)
        v[ix[''.join(sorted(b+z))]]+=1
        v[ix[''.join(sorted(b+x))]]-=1
        return v
    def sub(u,v):return [x-y for x,y in zip(u,v)]
    def add(u,v):return [x+y for x,y in zip(u,v)]
    def angle_options(a,b):
        va=rawvec(canonical_angle(a));vb=rawvec(canonical_angle(b))
        return [sub(va,vb),add(va,vb)]
    def directed_rel(u,x,v,y):
        t1=u+x+v;t2=u+y+v
        va=rawvec(t1);vb=rawvec(t2)
        return [aa-bb for aa,bb in zip(va,vb)]
    cyc_rels=[]
    for q in basequads:
        q=list(q)
        for ii,jj in combinations(range(4),2):
            u,v=q[ii],q[jj];oth=[q[k] for k in range(4) if k not in (ii,jj)]
            if len(oth)==2:cyc_rels.append(directed_rel(u,oth[0],v,oth[1]))
    input_opts=[]
    for c in inputconds:
        if c[0]=='ang':input_opts.append(angle_options(c[1],c[2]))
    if not cyc_rels and not input_opts:return False
    target_opts=angle_options(hit[1],hit[2])
    import itertools as _it
    # cap accidental blowup; ordinary candidates have only one or two angle hypotheses
    if len(input_opts)>4:return False
    for signs in _it.product([0,1],repeat=len(input_opts)):
        rels=list(cyc_rels)+[input_opts[i][sg] for i,sg in enumerate(signs)]
        if not rels:continue
        R=np.array(rels,dtype=float);r0=np.linalg.matrix_rank(R,tol=1e-9)
        for tv in target_opts:
            if not any(tv):return True
            if np.linalg.matrix_rank(np.vstack([R,np.array(tv,dtype=float)]),tol=1e-9)==r0:return True
    return False


def reflection_symmetry_dimension_trap(conds,hit,n):
    """Heuristic for tangential lanes: reject forcing-the-symmetry problems where every
    hypothesis is invariant under a dihedral reflection and the expected dimension count
    already matches the symmetric subspace."""
    hsig=_hit_signature_for_symmetry(hit)
    if hsig is None:return False
    inp={geometry_condition_signature(c) for c in conds}
    # only meaningful when all hypotheses are equality-type geometric constraints
    for mp in dihedral_permutations(n):
        inv={v:k for k,v in mp.items()}
        if inv!=mp or all(mp[v]==v for v in mp):continue  # nonidentity reflections only
        rim={geometry_condition_signature(remap_geometry_condition(c,mp)) for c in conds}
        if rim!=inp:continue
        if _hit_signature_for_symmetry(remap_hit_for_symmetry(hit,mp))!=hsig:continue
        orbits=[];seen=set()
        for v in VALL[:n]:
            if v in seen:continue
            orb={v,mp[v]};seen|=orb;orbits.append(orb)
        symdim=len(orbits)-1       # tangent-length orbits minus one closure equation
        expected=(n-1)-len(conds)  # tangential n-gon shape dimension minus scalar hypotheses
        if symdim>=expected:return True
    return False


def dihedral_problem57_duplicate(conds,hit,n):
    """Direct or converse dihedral relabeling of Problem 57 (pentagons only)."""
    if n!=5:return False
    base=[remap_condition(c,{ch:ch for ch in VALL[:n]}) for c in conds]
    inp={canonical_cond_signature(c) for c in base}
    pprod=canonical_cond_signature(('prod','AB','DE','AC','AE'))
    pcyc=canonical_cond_signature(('cyc4','ACDE'))
    pang=canonical_cond_signature(('ang','ABC','CAE'))
    hitang=tuple(sorted([canonical_angle(hit[1]),canonical_angle(hit[2])])) if hit[0]=='vang' else None
    hitprod=tuple(sorted([tuple(sorted([''.join(sorted(hit[1][0])),''.join(sorted(hit[1][1]))])),tuple(sorted([''.join(sorted(hit[2][0])),''.join(sorted(hit[2][1]))]))])) if hit[0]=='vprod' else None
    for mp in dihedral_permutations(n):
        rcyc=canonical_cond_signature(remap_condition(('cyc4','ACDE'),mp))
        rprod=canonical_cond_signature(remap_condition(('prod','AB','DE','AC','AE'),mp))
        rang=canonical_cond_signature(remap_condition(('ang','ABC','CAE'),mp))
        ri={rcyc,rprod}
        rh_ang=tuple(sorted([canonical_angle(_dihedral_remap_vertex_string('ABC',mp)),canonical_angle(_dihedral_remap_vertex_string('CAE',mp))]))
        rh_prod=tuple(sorted([tuple(sorted([''.join(sorted(_dihedral_remap_vertex_string('AB',mp))),''.join(sorted(_dihedral_remap_vertex_string('DE',mp)))])),tuple(sorted([''.join(sorted(_dihedral_remap_vertex_string('AC',mp))),''.join(sorted(_dihedral_remap_vertex_string('AE',mp)))]))]))
        if inp==ri and hitang==rh_ang:return True
        convinp={rcyc,rang}
        if inp==convinp and hitprod==rh_prod:return True
    return False

def cyclic_fan_triangle_anglekeys(conds,basequads,n):
    """Derived angle equalities from cyclic supplementary angles plus a triangle fan.
    If angle XAZ and angle AXC are supplementary, with ray AC inside angle XAZ,
    triangle-angle subtraction gives angle CAZ = angle AXC."""
    V=VALL[:n];out=set()
    inputeq={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='ang'}
    for quad in basequads:
        for pr in cyc_quad_suppkeys_gpu(quad):
            for p,q in [(pr[0],pr[1]),(pr[1],pr[0])]:
                for c in conds:
                    if c[0]!='ang':continue
                    for r in (c[1],c[2]):
                        other=c[2] if r==c[1] else c[1]
                        if other!=p:continue
                        # r is supplementary to q. Require q=XAZ, r=AXC, with AC inside angle XAZ.
                        X,A,Z=q[0],q[1],q[2]
                        if len({X,A,Z})<3:continue
                        C=r[1]
                        if ''.join(sorted(r[0]+r[2]))!=''.join(sorted(A+X)):continue
                        if len({X,A,Z,C})<4 or any(x not in V for x in (X,A,Z,C)):continue
                        order=[x for x in V if x!=A]
                        try:ix,ic,iz=order.index(X),order.index(C),order.index(Z)
                        except ValueError:continue
                        def between(i,m,j):
                            if i<j:return i<m<j
                            return m>i or m<j
                        if not (between(ix,ic,iz) or between(iz,ic,ix)):continue
                        out.add(tuple(sorted([canonical_angle(C+A+Z),canonical_angle(A+X+C)])))
    return out

def cyclic_halfangle_forced_equalities(conds,n):
    """If a cyclic diagonal chord makes angle upv supplementary to uqv, and an input says
    angle(upv)=2*angle(uqv-side endpoint), then the triangle uqv is forced isosceles."""
    out=set()
    for cyc in [c for c in conds if c[0]=='cyc4']:
        supps=cyc_quad_suppkeys_gpu(cyc[1])
        for c in conds:
            if c[0]!='ang2':continue
            whole,half=c[1],c[2]
            for pr in supps:
                if whole not in pr:continue
                other=pr[0] if pr[1]==whole else pr[1]
                u,v,q=other[0],other[2],other[1]
                # half must be one of the two base angles at a chord endpoint in triangle uqv
                if half[1]==u and ''.join(sorted(half[0]+half[2]))==''.join(sorted(v+q)):
                    out.add(tuple(sorted([''.join(sorted(q+u)),''.join(sorted(q+v))])))
                elif half[1]==v and ''.join(sorted(half[0]+half[2]))==''.join(sorted(u+q)):
                    out.add(tuple(sorted([''.join(sorted(q+u)),''.join(sorted(q+v))])))
    return out

def linear_product_forced_length_equalities(conds,n):
    """Exact linear algebra on additive product equations (prod/ptol). If a difference
    Z·X-Z·Y lies in their rational span, nonzero Z cancels and X=Y."""
    import sympy as sp
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    def mon(a,b):return tuple(sorted([canonical_seg(*a),canonical_seg(*b)]))
    mons=set();raw=[]
    for c in conds:
        terms=[]
        if c[0]=='ptol':terms=[(1,c[1],c[2]),(1,c[3],c[4]),(-1,c[5],c[6])]
        elif c[0]=='prod':terms=[(1,c[1],c[2]),(-1,c[3],c[4])]
        else:continue
        row={}
        for sg,u,v in terms:
            m=mon(u,v);mons.add(m);row[m]=row.get(m,0)+sg
        raw.append(row)
    if not raw:return set()
    mons=sorted(mons);ix={m:i for i,m in enumerate(mons)}
    M=sp.Matrix([[r.get(m,0) for m in mons] for r in raw]);base=M.rank();out=set()
    for x,y in combinations(segs,2):
        for z in segs:
            ms=[mon(z,x),mon(z,y)]
            if ms[0]==ms[1] or any(m not in ix for m in ms):continue
            vec=[0]*len(mons);vec[ix[ms[0]]]=1;vec[ix[ms[1]]]=-1
            if M.vstack(M,sp.Matrix([vec])).rank()==base:
                out.add(tuple(sorted([x,y])));break
    return out



def swapped_ptol_forced_equalities(conds,n):
    """Detect the positive-length factor collapse from two Ptolemy-type equations:
    T+XZ-YW=0 and T+YZ-XW=0 imply (X-Y)(Z+W)=0, hence X=Y."""
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    def mon(a,b):return tuple(sorted([canonical_seg(*a),canonical_seg(*b)]))
    eqs=[]
    for c in conds:
        if c[0]!='ptol':continue
        d={mon(c[1],c[2]):1,mon(c[3],c[4]):1,mon(c[5],c[6]):-1}
        eqs.append(d)
    out=set()
    for e1,e2 in combinations(eqs,2):
        common=[m for m in e1 if m in e2 and e1[m]==e2[m]]
        for T in common:
            r1={m:sg for m,sg in e1.items() if m!=T}
            r2={m:sg for m,sg in e2.items() if m!=T}
            if len(r1)!=2 or len(r2)!=2:continue
            for x,y in combinations(segs,2):
                for z,w in permutations(segs,2):
                    a={mon(x,z):1,mon(y,w):-1}
                    b={mon(y,z):1,mon(x,w):-1}
                    if (r1==a and r2==b) or (r1==b and r2==a):
                        out.add(tuple(sorted([x,y])))
    return out


def implied_equalities_metric(conds,n):
    """Closure of segment equalities forced by monomial exponent arithmetic and cancellation in sum inputs."""
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(segs)}
    base=list(conds);inferred=set()
    for x,y in sorted(linear_product_forced_length_equalities(conds,n)|cyclic_halfangle_forced_equalities(conds,n)|swapped_ptol_forced_equalities(conds,n)):
        if not any(c[0]=='eq' and tuple(sorted([c[1],c[2]]))==(x,y) for c in base):
            base.append(('eq',x,y));inferred.add((x,y))
    def cls_key(extra):
        parent={s:s for s in segs}
        def find(x):
            while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
            return x
        def union(a,b):
            ra,rb=find(a),find(b)
            if ra!=rb:parent[rb]=ra
        for c in base+extra:
            if c[0]=='eq' and c[1] in parent and c[2] in parent:union(c[1],c[2])
        return parent,find
    changed=True
    while changed:
        changed=False
        # perpendicular-bisector propagation: if XA=XB and line XY is perpendicular to AB,
        # then Y also lies on the perpendicular bisector, so YA=YB.
        for ce in list(base):
            if ce[0]!='eq':continue
            s1,s2=canonical_seg(*ce[1]),canonical_seg(*ce[2])
            common=set(s1)&set(s2)
            if len(common)!=1:continue
            x=list(common)[0]
            a=(set(s1)-{x}).pop();b=(set(s2)-{x}).pop()
            ends={a,b}
            for cp in list(base):
                if cp[0]!='perp':continue
                for line,baseg in [(canonical_seg(*cp[1]),canonical_seg(*cp[2])),(canonical_seg(*cp[2]),canonical_seg(*cp[1]))]:
                    if set(baseg)!=ends or x not in line:continue
                    y=line[0] if line[1]==x else line[1]
                    key=tuple(sorted([canonical_seg(y,a),canonical_seg(y,b)]))
                    if key[0]!=key[1] and not any(c2[0]=='eq' and tuple(sorted([c2[1],c2[2]]))==key for c2 in base):
                        base.append(('eq',key[0],key[1]));inferred.add(key);changed=True
                        break
                if changed:break
            if changed:break
        if changed:continue
        # monomial exponent consequences
        for a,b in combinations(segs,2):
            key=tuple(sorted([a,b]))
            if any(c[0]=='eq' and tuple(sorted([c[1],c[2]]))==key for c in base):continue
            if multiplicative_trivial(base,('veq',key[0],key[1]),n):
                base.append(('eq',key[0],key[1]));inferred.add(key);changed=True
                break
        if changed:continue
        # isosceles triangle equalities forced by transitive angle/half-angle inputs
        for aa,bb,cc in combinations(sorted(set(''.join(segs))),3):
            pass
        verts=sorted(set(''.join(segs)))
        for cen in verts:
            others=[x for x in verts if x!=cen]
            for a,b in combinations(others,2):
                ang1=canonical_angle(a+b+cen)  # center b? placeholder corrected below
                # sides cen-a and cen-b are equal iff angles at b and a opposite them are equal
                x=canonical_angle(cen+b+a)
                y=canonical_angle(cen+a+b)
                if x!=y and (input_implies_angle_equality(conds,x,y) or fan_angle_linear_trivial(conds,x,y,n)):
                    key=tuple(sorted([canonical_seg(cen,a),canonical_seg(cen,b)]))
                    if key[0]!=key[1] and not any(c2[0]=='eq' and tuple(sorted([c2[1],c2[2]]))==key for c2 in base):
                        base.append(('eq',key[0],key[1]));inferred.add(key);changed=True
                        break
            if changed:break
        if changed:continue
        # additive linear-span consequences among length equalities and two-term sums
        parent,find=cls_key([])
        rows=[]
        def lvec(terms):
            vv=np.zeros(len(segs))
            for ss,e in terms:
                r=find(ss)
                if r in ix:vv[ix[r]]+=e
            return vv
        for c in base:
            if c[0]=='eq':rows.append(lvec([(c[1],1),(c[2],-1)]))
            elif c[0]=='sum':rows.append(lvec([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)]))
        if rows:
            R=np.array(rows,dtype=float).T
            for a,b in combinations(segs,2):
                if find(a)==find(b):continue
                tv=lvec([(a,1),(b,-1)])
                if np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.column_stack([R,tv]),tol=1e-9):
                    key=tuple(sorted([a,b]))
                    base.append(('eq',key[0],key[1]));inferred.add(key);changed=True
                    break
        if changed:continue
        # additive cancellation inside sum conditions
        parent,find=cls_key([])
        from collections import Counter
        for c in conds:
            if c[0]!='sum':continue
            L=Counter([find(c[1]),find(c[2])]);R=Counter([find(c[3]),find(c[4])])
            for x in list(set(L)|set(R)):
                m=min(L[x],R[x]);L[x]-=m;R[x]-=m
                if L[x]==0:del L[x]
                if R[x]==0:del R[x]
            if sum(L.values())==1 and sum(R.values())==1:
                aa=list(L.elements())[0];bb=list(R.elements())[0]
                if aa!=bb:
                    key=tuple(sorted([aa,bb]))
                    if not any(c2[0]=='eq' and tuple(sorted([c2[1],c2[2]]))==key for c2 in base):
                        base.append(('eq',key[0],key[1]));inferred.add(key);changed=True
                        break
    return sorted(inferred),base


def multiplicative_trivial(conds,hit,n):
    """Detect length products/equalities in the rational multiplicative span of input eq/prod/prod3 relations."""
    if hit[0] not in ('veq','vprod','vprod3'):return False
    V=VALL[:n]
    segs=[''.join(x) for x in combinations(V,2)]
    ix={s:i for i,s in enumerate(segs)}
    def vec(terms):
        v=[0]*len(segs)
        for s,e in terms:
            if s in ix:v[ix[s]]+=e
        return v
    rels=[]
    for c in conds:
        if c[0]=='eq':rels.append(vec([(c[1],1),(c[2],-1)]))
        elif c[0]=='prod':rels.append(vec([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)]))
        elif c[0]=='prod3':rels.append(vec([(c[1],1),(c[2],1),(c[3],1),(c[4],-1),(c[5],-1),(c[6],-1)]))
    if hit[0]=='veq':tv=vec([(hit[1],1),(hit[2],-1)])
    elif hit[0]=='vprod':tv=vec([(hit[1][0],1),(hit[1][1],1),(hit[2][0],-1),(hit[2][1],-1)])
    else:tv=vec([(hit[1][0],1),(hit[1][1],1),(hit[1][2],1),(hit[2][0],-1),(hit[2][1],-1),(hit[2][2],-1)])
    if not any(tv):return True
    try:
        if not rels:return False
        R=np.array(rels,dtype=float).T
        aug=np.column_stack([R,np.array(tv,dtype=float)])
        return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(aug,tol=1e-9)
    except Exception:return False


def additive_product_trivial(conds,hit,inputkeys=None):
    """Detect additive Ptolemy-type target equations in the linear span of input prod/ptol relations.
    Monomials are unordered pairs of length-equivalence classes."""
    if hit[0]!='vptol':return False
    rep=canon_seg_reps(inputkeys or set())
    def mon(a,b):return tuple(sorted([rep(a),rep(b)]))
    rows=[];mons=set()
    def addrow(terms):
        for m,e in terms:mons.add(m)
        rows.append(terms)
    for c in conds:
        if c[0]=='prod':addrow([(mon(c[1],c[2]),1),(mon(c[3],c[4]),-1)])
        elif c[0]=='ptol':addrow([(mon(c[1],c[2]),1),(mon(c[3],c[4]),1),(mon(c[5],c[6]),-1)])
    tterms=[(mon(hit[1][0],hit[1][1]),1),(mon(hit[2][0],hit[2][1]),1),(mon(hit[3][0],hit[3][1]),-1)]
    for m,e in tterms:mons.add(m)
    if not rows:return False
    ml=sorted(mons);ix={m:i for i,m in enumerate(ml)}
    def vec(terms):
        v=np.zeros(len(ml))
        for m,e in terms:v[ix[m]]+=e
        return v
    R=np.array([vec(r) for r in rows],dtype=float).T
    tv=vec(tterms)
    if not np.any(tv):return True
    aug=np.column_stack([R,tv])
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(aug,tol=1e-9)


def ptol_monomial_key(a,b):
    return tuple(sorted([canonical_seg(*a),canonical_seg(*b)]))

def cyclic_ptol_repackaging(c,basequads,n):
    """Detect a Ptolemy relation which differs from ordinary Ptolemy in an already
    cyclic quadruple by just one monomial on each side. Such an input is only a
    length-product equality disguised as a three-term Ptolemy relation."""
    if c[0]!='ptol':return False
    def terms(cc):
        return {ptol_monomial_key(cc[1],cc[2]):1,ptol_monomial_key(cc[3],cc[4]):1,ptol_monomial_key(cc[5],cc[6]):-1}
    tin=terms(c)
    for q in basequads:
        cc=('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3])
        diff={}
        for m,e in tin.items():diff[m]=diff.get(m,0)+e
        for m,e in terms(cc).items():diff[m]=diff.get(m,0)-e
        nz={m:e for m,e in diff.items() if e}
        if len(nz)<=2:return True
    return False

def scaled_ptol_multiplicative_trivial(conds,hit,n):
    """Detect a Ptolemy target that is only a termwise common rescaling of an input/cyclic
    Ptolemy equation, where the equality of the three scale factors follows from the
    multiplicative span of input eq/prod/prod3 relations."""
    if hit[0]!='vptol':return False
    import sympy as sp
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(segs)}
    def sv(s):
        v=[0]*len(segs)
        if s in ix:v[ix[s]]+=1
        return v
    def mv(a,b):
        va=sv(canonical_seg(*a));vb=sv(canonical_seg(*b))
        return [x+y for x,y in zip(va,vb)]
    def subv(u,v):return [x-y for x,y in zip(u,v)]
    rels=[]
    for c in conds:
        if c[0]=='eq':rels.append(subv(sv(canonical_seg(*c[1])),sv(canonical_seg(*c[2]))))
        elif c[0]=='prod':rels.append(subv(mv(c[1],c[2]),mv(c[3],c[4])))
        elif c[0]=='prod3':
            lhs=[x+y+z for x,y,z in zip(sv(canonical_seg(*c[1])),sv(canonical_seg(*c[2])),sv(canonical_seg(*c[3])))]
            rhs=[x+y+z for x,y,z in zip(sv(canonical_seg(*c[4])),sv(canonical_seg(*c[5])),sv(canonical_seg(*c[6])))]
            rels.append(subv(lhs,rhs))
    if not rels:return False
    R=sp.Matrix(rels).T;base=R.rank()
    def inspan(v):return R.vstack if False else (sp.Matrix.hstack(R,sp.Matrix(v)).rank()==base)
    def ptparts_posneg(c):return [mv(c[1],c[2]),mv(c[3],c[4])],mv(c[5],c[6])
    bases=[]
    for c in conds:
        if c[0]=='ptol':bases.append(ptparts_posneg(c))
    tp=[mv(hit[1][0],hit[1][1]),mv(hit[2][0],hit[2][1])];tq=mv(hit[3][0],hit[3][1])
    for bp,bq in bases:
        for order in [(0,1),(1,0)]:
            diffs=[]
            for ti,bi in [(0,order[0]),(1,order[1])]:
                diffs.append(subv(tp[ti],bp[bi]))
            diffs.append(subv(tq,bq))
            ok=True
            for i,j in [(0,1),(0,2)]:
                dd=subv(diffs[i],diffs[j])
                if not inspan(dd):ok=False;break
            if ok:return True
    return False


def additive_sum_trivial(conds,hit,inputkeys=None):
    """Detect two-term length-sum targets in the linear span of input length equalities and sums."""
    if hit[0]!='vsum':return False
    rep=canon_seg_reps(inputkeys or set())
    segs=set();rows=[]
    def addrow(terms):
        for s,e in terms:segs.add(rep(s))
        rows.append([(rep(s),e) for s,e in terms])
    for c in conds:
        if c[0]=='eq':addrow([(c[1],1),(c[2],-1)])
        elif c[0]=='sum':addrow([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)])
    tterms=[(rep(hit[1][0]),1),(rep(hit[1][1]),1),(rep(hit[2][0]),-1),(rep(hit[2][1]),-1)]
    for s,e in tterms:segs.add(s)
    if not rows:return False
    sl=sorted(segs);ix={s:i for i,s in enumerate(sl)}
    def vec(terms):
        v=np.zeros(len(sl))
        for s,e in terms:v[ix[s]]+=e
        return v
    R=np.array([vec(r) for r in rows],dtype=float).T
    tv=vec(tterms)
    if not np.any(tv):return True
    aug=np.column_stack([R,tv])
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(aug,tol=1e-9)


def canon_seg_reps(inputkeys):
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:
            if rb<ra:parent[ra]=rb
            else:parent[rb]=ra
    for kk in inputkeys:
        if kk[0]=='eq':union(kk[1],kk[2])
    return lambda s:(find(s) if s in parent else s)

def canon_prod3_key(trip1,trip2,inputkeys):
    rep=canon_seg_reps(inputkeys)
    a=tuple(sorted(rep(x) for x in trip1));b=tuple(sorted(rep(x) for x in trip2))
    return tuple(sorted([a,b]))

_PROD3_CACHE={}
def _prod3_entries(n):
    if n in _PROD3_CACHE:return _PROD3_CACHE[n]
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(segs)}
    entries=[]
    for ss in combinations(segs,6):
        # partition into unordered triples; fix ss[0] on the left to avoid side duplication
        for other2 in combinations(range(1,6),2):
            li=(0,)+tuple(other2);ri=tuple(x for x in range(1,6) if x not in other2)
            left=tuple(sorted(ss[q] for q in li));right=tuple(sorted(ss[q] for q in ri))
            inds=(tuple(ix[x] for x in left),tuple(ix[x] for x in right))
            entries.append(((left,right),inds))
    arr=np.array([x[1] for x in entries],dtype=int)
    _PROD3_CACHE[n]=(entries,arr)
    return entries,arr

def vertex_prod3_relations(P,n,inputprod3keys,inputkeys=None):
    """Scan equal products of three segment lengths (nonlinear metric conclusions)."""
    if inputkeys is None:inputkeys=set()
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    Larr=np.array([np.linalg.norm(P[V.index(s[0])]-P[V.index(s[1])]) for s in segs])
    entries,arr=_prod3_entries(n)
    if not len(arr):return set()
    prod=Larr[arr[:,0,:]].prod(1)-Larr[arr[:,1,:]].prod(1)
    scale=np.maximum(1.0,np.abs(Larr[arr[:,0,:]].prod(1)))
    good=np.where(np.abs(prod)<1e-9*scale)[0]
    out=set()
    for ii in good:
        left,right=entries[int(ii)][0]
        key=canon_prod3_key(left,right,inputkeys)
        if key[0]==key[1] or key in inputprod3keys:continue
        out.add(('vprod3',left,right))
    return out


def canon_ptol_key(p1,p2,p3,inputkeys=None):
    if inputkeys is not None:
        rep=canon_seg_reps(inputkeys)
    else:rep=lambda x:x
    a=tuple(sorted(rep(x) for x in p1));b=tuple(sorted(rep(x) for x in p2));c=tuple(sorted(rep(x) for x in p3))
    return (tuple(sorted([a,b])),c)

_PTOL_CACHE={}
def _ptol_entries(n):
    if n in _PTOL_CACHE:return _PTOL_CACHE[n]
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(segs)}
    entries=[]
    for ss in combinations(segs,6):
        pairparts=set()
        rest0=list(range(1,6))
        for j in rest0:
            rem=[x for x in rest0 if x!=j]
            for k,l in combinations(rem,2):
                last=[x for x in rem if x not in (k,l)]
                pairs=tuple(sorted([tuple(sorted([0,j])),tuple(sorted([k,l])),tuple(sorted([last[0],last[1]]))]))
                pairparts.add(pairs)
        for pairs in pairparts:
            for ri in range(3):
                res=pairs[ri];pos=[pairs[q] for q in range(3) if q!=ri]
                names=(tuple(sorted([ss[pos[0][0]],ss[pos[0][1]]])),tuple(sorted([ss[pos[1][0]],ss[pos[1][1]]])),tuple(sorted([ss[res[0]],ss[res[1]]])))
                flat=(names[0][0],names[0][1],names[1][0],names[1][1],names[2][0],names[2][1])
                classical=classical_ptolemy_pattern(flat,n)
                inds=((ix[names[0][0]],ix[names[0][1]]),(ix[names[1][0]],ix[names[1][1]]),(ix[names[2][0]],ix[names[2][1]]))
                entries.append((names,classical,inds))
    arr=np.array([x[2] for x in entries],dtype=int)
    _PTOL_CACHE[n]=(entries,arr)
    return entries,arr

def vertex_ptol_relations(P,n,inputptolkeys,inputkeys=None):
    """Scan additive two-product equals product relations among six distinct segments."""
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    Larr=np.array([np.linalg.norm(P[V.index(s[0])]-P[V.index(s[1])]) for s in segs])
    entries,arr=_ptol_entries(n)
    if not len(arr):return set()
    prod=Larr[arr[:,:,0]]*Larr[arr[:,:,1]]
    val=prod[:,0]+prod[:,1]-prod[:,2]
    scale=np.maximum(1.0,np.abs(prod[:,2]))
    good=np.where(np.abs(val)<1e-9*scale)[0]
    out=set()
    for ii in good:
        names,classical,inds=entries[int(ii)]
        dynkey=canon_ptol_key(names[0],names[1],names[2],inputkeys)
        if classical or dynkey in inputptolkeys:continue
        out.add(('vptol',)+names)
    return out


def canon_sum_key(pairs,inputkeys):
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:
            if rb<ra:parent[ra]=rb
            else:parent[rb]=ra
    for kk in inputkeys:
        if kk[0]=='eq':union(kk[1],kk[2])
    def cr(p):return tuple(sorted([find(p[0]),find(p[1])]))
    a,b=pairs
    return tuple(sorted([cr(a),cr(b)]))

def vertex_area_sum_relations(P,n,inputsumkeys,inputareakeys,inputkeys=None):
    """Scan equal triangle areas and equal two-segment sums, suppressing equality-class tautologies."""
    V=VALL[:n]
    segs=[''.join(x) for x in combinations(V,2)]
    L={s:np.linalg.norm(P[V.index(s[0])]-P[V.index(s[1])]) for s in segs}
    def area(t):
        a,b,c=[P[V.index(x)] for x in t]
        return abs(np.cross(b-a,c-a))/2
    out=set()
    tris=[''.join(x) for x in combinations(V,3)]
    for t1,t2 in combinations(tris,2):
        key=tuple(sorted([t1,t2]))
        if key in inputareakeys:continue
        # equal areas on a common base are usually a thin equidistance/parallel encoding
        if len(set(t1)&set(t2))>=2:continue
        if abs(area(t1)-area(t2))<1e-9:
            out.add(('varea',)+key)
    pairkeys=[]
    for s1,s2 in combinations(segs,2):pairkeys.append(tuple(sorted([s1,s2])))
    for p1,p2 in combinations(pairkeys,2):
        if set(p1)&set(p2):continue
        key=tuple(sorted([p1,p2]))
        if inputkeys is not None:
            ck=canon_sum_key(key,inputkeys)
            if ck[0]==ck[1]:continue
            if ck in inputsumkeys:continue
        if key in inputsumkeys:continue
        val=L[p1[0]]+L[p1[1]]-L[p2[0]]-L[p2[1]]
        if abs(val)<1e-9:out.add(('vsum',p1,p2))
    return out


def _oriented_pair_add(d,i,j,val):
    if i==j:return
    if i<j:d[(i,j)]=d.get((i,j),0.0)+val
    else:d[(j,i)]=d.get((j,i),0.0)-val

def areasum_pair_coeffs(tris,n):
    """Coefficients of a signed sum of oriented triangle areas in the x_i cross x_j basis."""
    V=VALL[:n];ix={v:i for i,v in enumerate(V)};d={}
    for tr,sgn in tris:
        ids=[ix[x] for x in tr]
        for a,b in [(ids[0],ids[1]),(ids[1],ids[2]),(ids[2],ids[0])]:
            _oriented_pair_add(d,a,b,0.5*sgn)
    return {k:v for k,v in d.items() if abs(v)>1e-12}


def linear_area_forced_equalities(conds,n):
    """Exact linear algebra on oriented triangle areas, including the universal two-way
    triangulation identity of every convex quadruple. Returns forced triangle-area equalities."""
    import sympy as sp
    V=VALL[:n];tris=[''.join(x) for x in combinations(V,3)];ix={t:i for i,t in enumerate(tris)}
    rows=[]
    def addcomb(parts):
        row=[0]*len(tris)
        for t,sg in parts:
            tt=''.join(sorted(t))
            # sorted triples are positively oriented in hull-order convex position
            row[ix[tt]]+=sg
        rows.append(row)
    for q in combinations(V,4):
        q=list(q)
        addcomb([(q[0]+q[1]+q[2],1),(q[0]+q[2]+q[3],1),(q[0]+q[1]+q[3],-1),(q[1]+q[2]+q[3],-1)])
    for c in conds:
        if c[0]=='area':addcomb([(c[1],1),(c[2],-1)])
        elif c[0]=='areasum':addcomb([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)])
    if len(rows)<=len(list(combinations(V,4))):return set()
    M=sp.Matrix(rows);base=M.rank();out=set()
    for a,b in combinations(tris,2):
        vec=[0]*len(tris);vec[ix[a]]=1;vec[ix[b]]=-1
        if M.vstack(M,sp.Matrix([vec])).rank()==base:out.add((a,b))
    return out

def same_side_of_line(u,v,w,n):
    """Whether v,w lie in the same boundary chain of convex polygon split by line u."""
    V=VALL[:n]
    a,b=u
    if a not in V or b not in V or v not in V or w not in V:return False
    ia,ib=V.index(a),V.index(b)
    # boundary vertices strictly on each chain between endpoints
    cur=(ia+1)%n;chain1=[]
    while cur!=ib:chain1.append(V[cur]);cur=(cur+1)%n
    chain2=[x for x in V if x not in chain1 and x not in (a,b)]
    return (v in chain1 and w in chain1) or (v in chain2 and w in chain2)

def linear_area_hidden_parallel_equalities(conds,n):
    """Infer forced parallel vertex lines from forced equal areas sharing a base."""
    out=set()
    for x,y in linear_area_forced_equalities(conds,n):
        sx,sy=set(x),set(y)
        sh=list(sx&sy)
        if len(sh)!=2:continue
        base=''.join(sorted(sh))
        ox=list(sx-sy);oy=list(sy-sx)
        if len(ox)==len(oy)==1 and same_side_of_line(base,ox[0],oy[0],n):
            z=''.join(sorted(ox[0]+oy[0]))
            out.add(tuple(sorted([base,z])))
    return out


def linear_area_hidden_midpoint_equalities(conds,n):
    """Infer forced median/midpoint intersections from forced equal areas sharing a base.
    If C,E are on opposite boundary chains of line AD and [ACD]=[ADE], then AD bisects CE."""
    out=set()
    for x,y in linear_area_forced_equalities(conds,n):
        sx,sy=set(x),set(y)
        sh=list(sx&sy)
        if len(sh)!=2:continue
        base=''.join(sorted(sh))
        ox=list(sx-sy);oy=list(sy-sx)
        if len(ox)==len(oy)==1 and not same_side_of_line(base,ox[0],oy[0],n):
            z=''.join(sorted(ox[0]+oy[0]))
            if z!=base:out.add((base,z))
    return out

def hidden_parallel_areasum(cond,n):
    """Detect whether a 4-term areasum condition is algebraically just cross(u,v)=0
    for one pair of vertex segments (a camouflaged parallelism)."""
    if cond[0]!='areasum':return None
    tris=[(cond[1],1),(cond[2],1),(cond[3],-1),(cond[4],-1)]
    got=areasum_pair_coeffs(tris,n)
    if len(got)!=4:return None
    V=VALL[:n]
    vals=list(got.values());scale=vals[0]
    if abs(scale)<1e-12:return None
    ngot={k:v/scale for k,v in got.items()}
    for a,b,c,d in combinations(range(n),4):
        # test all perfect-matchings as segment pairs; cross products use oriented endpoints,
        # but proportionality makes endpoint orientation irrelevant.
        for x,y in [((a,b),(c,d)),((a,c),(b,d)),((a,d),(b,c))]:
            pat={}
            def addpair(i,j,val):_oriented_pair_add(pat,i,j,val)
            (i1,i2),(j1,j2)=x,y
            addpair(i1,j1,1);addpair(i1,j2,-1);addpair(i2,j1,-1);addpair(i2,j2,1)
            pat={k:v for k,v in pat.items() if abs(v)>1e-12}
            if len(pat)!=4 or set(pat)!=set(got):continue
            ratios=[got[k]/pat[k] for k in pat]
            if max(ratios)-min(ratios)<1e-9:
                return (V[x[0]]+V[x[1]],V[y[0]]+V[y[1]])
    return None

def areasum_hidden_parallel_trivial(conds,hit,n):
    """Reject families/hits where an input or output areasum is only a restated parallelism."""
    ps=[]
    for c in conds:
        q=hidden_parallel_areasum(c,n)
        if q is not None:ps.append(q)
    if hit[0] in ('vareasum','areasum'):
        if hit[0]=='vareasum':hc=('areasum',)+tuple(''.join(x) for x in hit[1:]+[])
        else:hc=hit
        # vareasum layout differs: (vareasum,(tri1,tri2),(tri3,tri4)); normalize below
        if hit[0]=='vareasum':
            hc=('areasum',''.join(hit[1][0]),''.join(hit[1][1]),''.join(hit[2][0]),''.join(hit[2][1]))
        q=hidden_parallel_areasum(hc,n)
        if q is not None:ps.append(q)
    if not ps:return False
    # If the hit is literally one of those parallelisms (or transitive through input parallels), reject.
    reps={}
    def canonseg(s):return tuple(sorted(s))
    pars=[]
    for c in conds:
        if c[0]=='para':pars.append((canonseg(c[1]),canonseg(c[2])))
        elif c[0]=='areasum':
            q=hidden_parallel_areasum(c,n)
            if q is not None:pars.append((canonseg(q[0]),canonseg(q[1])))
    for hp in ps:
        if hit[0]=='vpara' and canonseg(hit[1])==canonseg(hp[0]) and canonseg(hit[2])==canonseg(hp[1]):return True
    # A family whose only nonlinear-looking area coupling is a bare parallelism is not a valid
    # nonlinear/circular family for this mandate.
    return True


def areasum_coeff_matrix(tris,n):
    d=areasum_pair_coeffs(tris,n);M=np.zeros((n,n))
    for (i,j),v in d.items():M[i,j]=v;M[j,i]=-v
    return M

def affine_rank2_areasum_terms(tris,n):
    """Nonzero rank-2 oriented-area combinations are a single cross product of affine
    direction combinations, hence pure affine parallelism in disguise (rank 0 is universal)."""
    M=areasum_coeff_matrix(tris,n)
    r=np.linalg.matrix_rank(M,tol=1e-10)
    return r==2

def affine_rank2_areasum(cond,n):
    if cond[0]!='areasum':return False
    return affine_rank2_areasum_terms([(cond[1],1),(cond[2],1),(cond[3],-1),(cond[4],-1)],n)


def fan_angle_vectors(angles,n,skip_centers=frozenset()):
    """Linear representations of hull-vertex angles as sums of adjacent fan gaps.
    Returns (vector-list, usable-mask). Interior-point-centered angles are excluded because
    their ray order is not fixed by the hull order."""
    V=VALL[:n]
    # variables are (center,gap-index); flatten densely
    var={};cnt=0;orders={}
    for cen in V:
        vi=V.index(cen);others=[V[(vi+1+q)%n] for q in range(n-1)]
        orders[cen]={x:i for i,x in enumerate(others)}
        for j in range(n-2):var[(cen,j)]=cnt;cnt+=1
    rows=[];ok=[]
    for t in angles:
        vv=np.zeros(cnt);good=len(t)==3 and t[1] in V and t[1] not in skip_centers
        if good:
            cen=t[1];pos=orders[cen]
            if t[0] in pos and t[2] in pos:
                a,b=sorted([pos[t[0]],pos[t[2]]])
                for j in range(a,b):vv[var[(cen,j)]]=1.0
            else:good=False
        rows.append(vv);ok.append(good)
    return rows,ok

def fan_angle_linear_trivial(conds,x,y,n,skip_centers=frozenset()):
    """Detect angle equalities forced by linear fan-angle addition plus input angle/half-angle
    equalities. This is a rigorous convex-hull angle-chase fragment (no metric content)."""
    if x==y:return True
    angles=[];rows=[]
    # collect every angle appearing in inputs/target
    for c in conds:
        if c[0] in ('ang','ang2'):angles += [c[1],c[2]]
    angles += [x,y]
    angles=list(dict.fromkeys(angles))
    vec,ok=fan_angle_vectors(angles,n,skip_centers);amap={t:i for i,t in enumerate(angles)}
    if not ok[amap[x]] or not ok[amap[y]]:return False
    eqrows=[]
    for c in conds:
        if c[0]=='ang':
            i,j=amap[c[1]],amap[c[2]]
            if ok[i] and ok[j]:eqrows.append(vec[i]-vec[j])
        elif c[0]=='ang2':
            i,j=amap[c[1]],amap[c[2]]
            if ok[i] and ok[j]:eqrows.append(vec[i]-2*vec[j])
    tv=vec[amap[x]]-vec[amap[y]]
    if not eqrows:return False
    R=np.array(eqrows,dtype=float)
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.vstack([R,tv]),tol=1e-9)


def side_angle_collinearity_trivial(conds,hit,n):
    """If input angles force ∠UVR=∠WVR where VR is a polygon side, then in a convex
    configuration U,W lie in the same half-plane and the rays VU,VW coincide: U,V,W collinear.
    This is a two-line convexity angle chase, not a deep incidence."""
    if hit[0]!='vcoll' or len(hit[1])!=3:return False
    V=VALL[:n];pts=hit[1]
    sides={canonical_seg(V[i],V[(i+1)%n]) for i in range(n)}
    for v in pts:
        others=[x for x in pts if x!=v]
        if len(others)!=2:continue
        u,w=others
        for r in V:
            if r in pts or r==v:continue
            if canonical_seg(v,r) not in sides:continue
            a1=canonical_angle(u+v+r);a2=canonical_angle(w+v+r)
            if input_implies_angle_equality(conds,a1,a2):return True
    return False


def cross_segment_coeff_matrix(s1,s2,n):
    V=VALL[:n];ix={v:i for i,v in enumerate(V)}
    a,b=[ix[x] for x in s1];c,d=[ix[x] for x in s2]
    M=np.zeros((n,n))
    def add(i,j,val):
        if i==j:return
        if i<j:M[i,j]+=val;M[j,i]-=val
        else:M[j,i]-=val;M[i,j]+=val
    # (b-a) cross (d-c)
    add(b,d,1);add(b,c,-1);add(a,d,-1);add(a,c,1)
    return M

def area_condition_matrix(c,n):
    if c[0]=='area':
        return areasum_coeff_matrix([(c[1],1),(c[2],-1)],n)
    if c[0]=='areasum':
        return areasum_coeff_matrix([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)],n)
    return None

def parallel_area_linear_trivial(conds,hit,n):
    """If cross(u,v) is an exact linear combination of input oriented-area forms,
    the parallelism follows by pure bilinear algebra (before any geometry)."""
    if hit[0]!='vpara':return False
    T=cross_segment_coeff_matrix(hit[1],hit[2],n).reshape(-1)
    rows=[]
    for c in conds:
        M=area_condition_matrix(c,n)
        if M is not None:rows.append(M.reshape(-1))
    if not rows:return False
    R=np.array(rows,dtype=float)
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.vstack([R,T]),tol=1e-9)


def hidden_parallel_scan_trivial(conds,hit,n):
    if hit[0]=='vareasum':
        hc=('areasum',''.join(hit[1][0]),''.join(hit[1][1]),''.join(hit[2][0]),''.join(hit[2][1]))
        return hidden_parallel_areasum(hc,n) is not None or affine_rank2_areasum(hc,n)
    if hit[0]=='vpara':
        if parallel_area_linear_trivial(conds,hit,n):return True
        hp={tuple(sorted(hit[1])),tuple(sorted(hit[2]))}
        for c in conds:
            q=hidden_parallel_areasum(c,n)
            if q is not None and {tuple(sorted(q[0])),tuple(sorted(q[1]))}==hp:return True
    return False


def forced_equilateral_triangles(conds,n):
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    parent={s:s for s in segs}
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[rb]=ra
    for c in conds:
        if c[0]=='eq' and c[1] in parent and c[2] in parent:union(c[1],c[2])
    out=[]
    for tri in combinations(V,3):
        ss=[canonical_seg(*x) for x in combinations(tri,2)]
        if find(ss[0])==find(ss[1])==find(ss[2]):out.append(''.join(tri))
    return out


def forced_reflection_axes(conds,n):
    """Pairs B,E both equidistant from A,C force BE to be the perpendicular-bisector
    reflection axis swapping A,C. Such inputs are partial-symmetry artifacts."""
    V=VALL[:n];segs=[''.join(x) for x in combinations(V,2)]
    parent={s:s for s in segs}
    def find(x):
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[rb]=ra
    for c in conds:
        if c[0]=='eq' and c[1] in parent and c[2] in parent:union(c[1],c[2])
    axes=[]
    for a,c in combinations(V,2):
        equ=[]
        for b in V:
            if b in (a,c):continue
            if find(canonical_seg(b,a))==find(canonical_seg(b,c)):equ.append(b)
        for x,y in combinations(equ,2):
            axes.append((a+c,x+y))
    return axes


def angle_cluster_collapse(acommon):
    """Three or more scan-equal angles in one transitive cluster usually indicate a rigid
    isosceles/equilateral/parallelism artifact rather than a deep theorem."""
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[ra]=rb
    for h in acommon:
        if h[0]=='vang':union(h[1],h[2])
    from collections import Counter
    cnt=Counter(find(h[1]) for h in acommon if h[0]=='vang')
    return bool(cnt) and max(cnt.values())>=3


def structural_simple_collapse(vcommon):
    """Several independent simple metric/affine consequences usually mean a rhombus,
    parallelogram, equilateral triangle, or other rigid symmetric artifact."""
    pars={tuple(sorted(h[1:])) for h in vcommon if h[0]=='vpara'}
    pers={tuple(sorted(h[1:])) for h in vcommon if h[0]=='vperp'}
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[ra]=rb
    for h in vcommon:
        if h[0]=='veq':union(h[1],h[2])
    eqreps={find(h[1]) for h in vcommon if h[0]=='veq'}
    return len(pars)+len(pers)+len(eqreps)>=2


def canon_areasum_key(pair1,pair2):
    a=tuple(sorted(''.join(sorted(x)) for x in pair1));b=tuple(sorted(''.join(sorted(x)) for x in pair2))
    return tuple(sorted([a,b]))

_AREASUM_CACHE={}
def _areasum_entries(n):
    if n in _AREASUM_CACHE:return _AREASUM_CACHE[n]
    V=VALL[:n];tris=[''.join(x) for x in combinations(V,3)];ix={t:i for i,t in enumerate(tris)}
    entries=[]
    for ss in combinations(tris,4):
        pairparts=set()
        for j in range(1,4):
            rem=[x for x in range(1,4) if x!=j]
            pairs=tuple(sorted([tuple(sorted([0,j])),tuple(sorted(rem))]))
            pairparts.add(pairs)
        for pairs in pairparts:
            left=tuple(sorted([ss[pairs[0][0]],ss[pairs[0][1]]]));right=tuple(sorted([ss[pairs[1][0]],ss[pairs[1][1]]]))
            inds=((ix[left[0]],ix[left[1]]),(ix[right[0]],ix[right[1]]))
            entries.append(((left,right),inds))
    arr=np.array([x[1] for x in entries],dtype=int)
    _AREASUM_CACHE[n]=(entries,arr)
    return entries,arr

def additive_area_trivial(conds,hit,n=None):
    """Detect area-sum targets in the linear span of input area/areasum equations."""
    if hit[0] not in ('vareasum','varea'):return False
    rows=[];tris=set()
    def addrow(terms):
        for t,e in terms:tris.add(''.join(sorted(t)))
        rows.append([(''.join(sorted(t)),e) for t,e in terms])
    for c in conds:
        if c[0]=='area':addrow([(c[1],1),(c[2],-1)])
        elif c[0]=='areasum':addrow([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)])
    if hit[0]=='varea':tterms=[(hit[1],1),(hit[2],-1)]
    else:tterms=[(hit[1][0],1),(hit[1][1],1),(hit[2][0],-1),(hit[2][1],-1)]
    for t,e in tterms:tris.add(''.join(sorted(t)))
    tterms=[(''.join(sorted(t)),e) for t,e in tterms]
    if not rows:return False
    tl=sorted(tris);ix={t:i for i,t in enumerate(tl)}
    def vec(terms):
        v=np.zeros(len(tl))
        for t,e in terms:v[ix[t]]+=e
        return v
    R=np.array([vec(r) for r in rows],dtype=float).T;tv=vec(tterms)
    if not np.any(tv):return True
    # Quotient out the universal oriented-area relations holding for every point configuration.
    if n is None:n=max(5,max((VALL.index(x)+1 for t in tris for x in t),default=5))
    alltris,ns=_area_nullspace(n)
    extra=[]
    for u in ns:
        vv=np.zeros(len(tl))
        for t,coef in zip(alltris,u):
            if t in ix:vv[ix[t]]=coef
        if np.linalg.norm(vv)>1e-9:extra.append(vv)
    if extra:R=np.column_stack([R,np.array(extra).T])
    return np.linalg.matrix_rank(R,tol=1e-9)==np.linalg.matrix_rank(np.column_stack([R,tv]),tol=1e-9)
_AREA_CTRL={}
def _area_controls(n):
    if n in _AREA_CTRL:return _AREA_CTRL[n]
    rng=np.random.RandomState(9917+n)
    rows=[]
    for z in range(80):
        Q=rng.randn(n,2)*2+np.arange(n)[:,None]*np.array([3.0,0.0])
        V=VALL[:n];vals=[]
        for tt in combinations(V,3):
            a,b,c=[Q[V.index(x)] for x in tt]
            vals.append(np.cross(b-a,c-a)/2)
        rows.append(np.array(vals))
    _AREA_CTRL[n]=([''.join(x) for x in combinations(VALL[:n],3)],np.array(rows))
    return _AREA_CTRL[n]
_AREA_NULL={}
def _area_nullspace(n):
    if n in _AREA_NULL:return _AREA_NULL[n]
    tris,M=_area_controls(n)
    _,sv,Vt=np.linalg.svd(M)
    rank=int(np.sum(sv>1e-10*(sv[0] if len(sv) else 1.0)))
    ns=Vt[rank:]
    _AREA_NULL[n]=(tris,ns)
    return tris,ns


def universal_area_relation(terms,n):
    """True if a signed linear triangle-area relation holds for random generic point sets."""
    tris,M=_area_controls(n);ix={t:i for i,t in enumerate(tris)}
    v=np.zeros(len(tris))
    for t,e in terms:v[ix[''.join(sorted(t))]]+=e
    return bool(np.max(np.abs(M@v))<1e-8)


def vertex_areasum_relations(P,n,inputareasumkeys):
    """Scan signed two-triangle area-sum equalities among four distinct triangles."""
    V=VALL[:n];tris=[''.join(x) for x in combinations(V,3)]
    vals=[]
    for t in tris:
        a,b,c=[P[V.index(x)] for x in t]
        vals.append(np.cross(b-a,c-a)/2)
    arrv=np.array(vals)
    entries,arr=_areasum_entries(n)
    if not len(arr):return set()
    val=arrv[arr[:,0,0]]+arrv[arr[:,0,1]]-arrv[arr[:,1,0]]-arrv[arr[:,1,1]]
    scale=np.maximum(1.0,np.abs(arrv[arr[:,0,0]]))
    good=np.where(np.abs(val)<1e-9*scale)[0]
    out=set()
    for ii in good:
        key,inds=entries[int(ii)]
        ck=canon_areasum_key(key[0],key[1])
        if ck in inputareasumkeys:continue
        terms=[(key[0][0],1),(key[0][1],1),(key[1][0],-1),(key[1][1],-1)]
        if universal_area_relation(terms,n):continue
        out.add(('vareasum',key[0],key[1]))
    return out


def concyc_trivial_by_angle_closure(hit,acommon,inputanglekeys,conds):
    eqv=concyc_angle_transfer_equiv(hit)
    if eqv is None:return False
    if eqv in acommon:return True
    if tuple(sorted(eqv[1:])) in inputanglekeys:return True
    return input_implies_angle_equality(conds,eqv[1],eqv[2])


def cyclic_center_effective(nm,basequads):
    if not nm.startswith('O') or len(nm)<4:return None
    vs=set(nm[1:])
    for q in basequads:
        qs=set(q)
        if len(vs)==3 and vs<qs:return qs
    return vs

def cyclic_center_trivial(hit,basequads,conds,n):
    """Circumcenter artifacts caused by explicit cyclic quadruples. Subtriangle centers of a
    cyclic quadruple all equal the quadruple center, and centers whose effective equidistant
    vertex sets share a chord lie on that chord's perpendicular bisector."""
    if not basequads:return False
    fields=[]
    if len(hit)>1:fields += str(hit[1]).split(',')
    if hit[0]=='coll3':fields += list(hit[1:])
    effs=[cyclic_center_effective(x,basequads) for x in fields]
    vals=[x for x in effs if x is not None]
    for a,b in combinations(range(len(vals)),2):
        if vals[a]==vals[b]:return True
    if hit[0]=='coll3':
        es=[cyclic_center_effective(x,basequads) for x in hit[1:]]
        if len(es)==3 and all(x is not None for x in es) and len(es[0]&es[1]&es[2])>=2:return True
    if hit[0] in ('perp','para') and len(hit)>2 and ',' in str(hit[1]):
        n1,n2=str(hit[1]).split(',')[:2]
        e1=cyclic_center_effective(n1,basequads);e2=cyclic_center_effective(n2,basequads)
        if e1 is not None and e2 is not None:
            common=e1&e2
            if len(common)>=2:
                uv=canonical_seg(*sorted(common)[:2]);seg=canonical_seg(*hit[2])
                if hit[0]=='perp' and uv==seg:return True
                for c in conds:
                    if hit[0]=='para' and c[0]=='perp' and {canonical_seg(*c[1]),canonical_seg(*c[2])}=={uv,seg}:return True
                    if hit[0]=='perp' and c[0]=='para' and {canonical_seg(*c[1]),canonical_seg(*c[2])}=={uv,seg}:return True
    return False


def cyc_quad_suppkeys_gpu(quad):
    """Unoriented supplementary same-chord angle pairs for diagonal chords of a cyclically ordered quadruple."""
    q=list(quad);out=set()
    for i,j in [(0,2),(1,3)]:
        a,b=q[i],q[j]
        oth=[x for x in q if x not in (a,b)]
        aa=canonical_angle(a+oth[0]+b);bb=canonical_angle(a+oth[1]+b)
        if aa!=bb:out.add(tuple(sorted([aa,bb])))
    return out

def angle_eq_supp_closure(eqkeys,suppseeds):
    """Small transitive equality/supplementarity closure for unoriented angles."""
    angles=set()
    for a,b in list(eqkeys)+list(suppseeds):angles.add(a);angles.add(b)
    parent={x:x for x in angles}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[rb]=ra
    for a,b in eqkeys:union(a,b)
    changed=True
    while changed:
        changed=False
        sp=set()
        for a,b in suppseeds:
            ra,rb=find(a),find(b)
            if ra!=rb:sp.add(tuple(sorted([ra,rb])))
        by={}
        for a,b in sp:
            by.setdefault(a,set()).add(b);by.setdefault(b,set()).add(a)
        for x,ys in list(by.items()):
            for y,z in combinations(sorted(ys),2):
                if find(y)!=find(z):union(y,z);changed=True
        suppseeds=sp
    supp=set()
    for a,b in suppseeds:
        ra,rb=find(a),find(b)
        if ra!=rb:supp.add(tuple(sorted([ra,rb])))
    return find,supp

def vertex_concyc_angle_chase_trivial(hit,anglefind,suppkeys):
    """A hidden cyclic quadruple is input-trivial if one same-chord angle equality
    (same-arc pair) or supplementary pair (opposite-arc pair) is already in the input closure."""
    if hit[0]!='vconcyc4':return False
    q=hit[1]
    for i,j in combinations(range(4),2):
        u,v=q[i],q[j]
        oth=[q[k] for k in range(4) if k not in (i,j)]
        p,r=oth
        a1=canonical_angle(u+p+v);a2=canonical_angle(u+r+v)
        ra,rb=anglefind(a1),anglefind(a2)
        samearc=(j-i)%4 in (1,3)
        if samearc and ra==rb:return True
        if (not samearc) and tuple(sorted([ra,rb])) in suppkeys:return True
    return False


def _xuv_cyclicity_angle_trivial(lines,u,v,w,anglefind,suppkeys):
    la,lb=lines
    for lineu,linev in [(la,lb),(lb,la)]:
        if u not in lineu or v not in linev:continue
        ou=lineu[0] if lineu[1]==u else lineu[1]
        ov=linev[0] if linev[1]==v else linev[1]
        av=canonical_angle(ov+v+w)
        au=canonical_angle(w+u+ou)
        ra,rb=anglefind(av),anglefind(au)
        if ra==rb:return True
        if tuple(sorted([ra,rb])) in suppkeys:return True
    return False

def xoncirc_angle_chase_trivial(hit,anglefind,suppkeys,basequads=()):
    """Reject intersection-on-circumcircle hits that are one-step input angle chases.
    If the target triple lies on an explicit cyclic base quadruple, use endpoint vertices
    from the parent lines plus any third base-circle vertex as an equivalent circle."""
    if hit[0]!='xoncirc':return False
    pr=parse_xobject(hit[1])
    if not pr:return False
    lines=tuple(pr);T=hit[2];l1,l2=lines
    for la,lb in [(l1,l2),(l2,l1)]:
        ua=[x for x in T if x in la];vb=[x for x in T if x in lb]
        if len(ua)==1 and len(vb)==1:
            u,v=ua[0],vb[0];rem=[x for x in T if x not in (u,v)]
            if len(rem)==1 and _xuv_cyclicity_angle_trivial(lines,u,v,rem[0],anglefind,suppkeys):return True
    for q0 in basequads:
        q=''.join(sorted(q0))
        if not set(T)<=set(q):continue
        for u in [x for x in q if x in l1]:
            for v in [x for x in q if x in l2]:
                if u==v:continue
                for w in q:
                    if w in (u,v):continue
                    if _xuv_cyclicity_angle_trivial(lines,u,v,w,anglefind,suppkeys):return True
    return False


def ang2_perp_bisector_linecoin_trivial(conds,hit,anglefind,suppkeys):
    """If alpha is supplementary to angle UDV and beta=alpha/2 is an angle between
    DU (or DV) and another line through U/V, then that other line is perpendicular to the
    internal bisector at D. This turns linecoin(gD,pDXY) into a one-line complement chase."""
    if hit[0]!='linecoin':return False
    parts=hit[1].split(',')
    for g in parts:
        if not (len(g)==2 and g.startswith('g')):continue
        d=g[1]
        for p in parts:
            if not p.startswith('p') or len(p)<4 or p[1]!=d:continue
            target=''.join(sorted(p[2:]))
            for c in conds:
                if c[0]!='ang2':continue
                big,small=c[1],c[2]
                if len(big)!=3 or len(small)!=3 or d not in (small[0],small[2]):continue
                # big and the angle at d subtend the same endpoints; in the cyclic closure they are supplementary
                end1,end2=big[0],big[2]
                atd=canonical_angle(end1+d+end2)
                if tuple(sorted([anglefind(big),anglefind(atd)])) not in suppkeys:continue
                center=small[1]
                if center not in (end1,end2):continue
                other=small[0] if small[2]==d else small[2]
                if ''.join(sorted(center+other))==target:return True
    return False


def connector_forced_vertex_line(pair,brianchon=False):
    """If two constructed intersections lie on a common polygon connector line, their join is that line.
    With brianchon=True in a tangential hexagon, X=(AD)∩(CF) is also treated as lying on BE."""
    if ',' not in pair:return None
    a,b=pair.split(',',1)
    if not (a.startswith('X') and b.startswith('X')):return None
    la=parse_xobject(a);lb=parse_xobject(b)
    if not la or not lb:return None
    sa=set(la);sb=set(lb)
    common=sa&sb
    if common:return sorted(common)[0]
    if brianchon:
        # Brianchon: AD, BE, CF concur in a tangential hexagon. Every pairwise
        # intersection of two of these lines is the same point, so it lies on the third too.
        mains={'AD','BE','CF'}
        for x,lines in [(a,sa),(b,sb)]:
            if len(lines)==2 and lines<=mains:
                other=sb if x==a else sa
                common2=other&mains
                if common2:return sorted(common2)[0]
    return None


def xoncirc_directed_angle_chase_trivial(inputconds,basequads,hit,n):
    """Directed line-direction linear algebra for intersection-on-circumcircle artifacts.
    X=l1∩l2 lies on (u v w) exactly when the directed angle between l1,l2 equals
    the directed angle between wu,wv. Test whether that line-direction equation is in
    the span of input angle equalities and cyclic-quadrilateral chord congruences."""
    if hit[0]!='xoncirc':return False
    pr=parse_xobject(hit[1])
    if not pr:return False
    l1,l2=pr;T=hit[2]
    V=VALL[:n];lines=[''.join(x) for x in combinations(V,2)];ix={s:i for i,s in enumerate(lines)}
    def li(a,b):
        s=''.join(sorted(a+b))
        return ix.get(s)
    def linevec(a,b):
        k=li(a,b)
        if k is None:return None
        v=[0]*len(lines);v[k]=1
        return v
    def sub(u,v):return [x-y for x,y in zip(u,v)]
    def order_at(b):
        i=V.index(b);return [V[(i+k)%n] for k in range(1,n)]
    def rawvec(t):
        x,b,z=t[0],t[1],t[2]
        if len({x,b,z})<3:return None
        v=[0]*len(lines)
        v[li(b,z)]+=1;v[li(b,x)]-=1
        return v
    def oriented_sign(t):
        x,b,z=t[0],t[1],t[2];oo=order_at(b)
        try:return 1 if oo.index(z)>oo.index(x) else -1
        except ValueError:return 1
    def unoriented_rel(a,b):
        ca=canonical_angle(a);cb=canonical_angle(b)
        va=rawvec(ca);vb=rawvec(cb)
        sa=oriented_sign(ca);sb=oriented_sign(cb)
        if sa==sb:return [sa*x-sb*y for x,y in zip(va,vb)]
        return [sa*x+sb*y for x,y in zip(va,vb)]
    def directed_rel(u,x,v,y):
        va=rawvec(u+x+v);vb=rawvec(u+y+v)
        return [aa-bb for aa,bb in zip(va,vb)]
    rels=[]
    for c in inputconds:
        if c[0]=='ang':rels.append(unoriented_rel(c[1],c[2]))
    for q0 in basequads:
        q=list(q0)
        for ii,jj in combinations(range(4),2):
            u,v=q[ii],q[jj];oth=[q[k] for k in range(4) if k not in (ii,jj)]
            if len(oth)==2:rels.append(directed_rel(u,oth[0],v,oth[1]))
    if not rels:return False
    R=np.array(rels,dtype=float);r0=np.linalg.matrix_rank(R,tol=1e-9)
    targets=[]
    def add_target(u,v,w):
        # (l1,l2) = (wu,wv), in line directions
        a=linevec(*l2);b=linevec(*l1);c=linevec(w,v);d=linevec(w,u)
        if None not in (a,b,c,d):targets.append(sub(sub(a,b),sub(c,d)))
    for u in T:
        if u not in l1:continue
        for v in T:
            if v==u or v not in l2:continue
            for w in T:
                if w not in (u,v):add_target(u,v,w)
    # If the hit triple lies on an input cyclic quadruple, any three vertices of that
    # quadruple determine the same circle; choose line-carrying vertices from the quadruple.
    for q0 in basequads:
        q=''.join(sorted(q0))
        if not set(T)<=set(q):continue
        for u in q:
            if u not in l1:continue
            for v in q:
                if v==u or v not in l2:continue
                for w in q:
                    if w not in (u,v):add_target(u,v,w)
    for tv in targets:
        if not any(tv):return True
        if np.linalg.matrix_rank(np.vstack([R,np.array(tv,dtype=float)]),tol=1e-9)==r0:return True
    return False

def connector_direction_input_trivial(hit,conds,n,brianchon=False):
    if hit[0] not in ('perp','para') or len(hit)<3 or ',' not in str(hit[1]):return False
    ln=connector_forced_vertex_line(hit[1],brianchon=brianchon)
    if not ln:return False
    target=''.join(sorted(hit[2]))
    if target==ln:return True
    for c in conds:
        if c[0]==hit[0] and {''.join(sorted(c[1])),''.join(sorted(c[2]))}=={ln,target}:return True
    return False


def pure_multiplicative_log_equalities(scanconds,n):
    """Exact log-linear algebra for pure product conditions. Returns degree-two product
    equalities lying in the rational row span of input prod/prod3 equations."""
    import sympy as sp
    V=VALL[:n];segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    ix={s:i for i,s in enumerate(segs)};rows=[]
    def addterm(row,sgn,s):row[ix[canonical_seg(*s)]]+=sgn
    for c in scanconds:
        if c[0]=='prod':
            row=[0]*len(segs);addterm(row,1,c[1]);addterm(row,1,c[2]);addterm(row,-1,c[3]);addterm(row,-1,c[4]);rows.append(row)
        elif c[0]=='prod3':
            row=[0]*len(segs);addterm(row,1,c[1]);addterm(row,1,c[2]);addterm(row,1,c[3]);addterm(row,-1,c[4]);addterm(row,-1,c[5]);addterm(row,-1,c[6]);rows.append(row)
    if not rows:return set()
    M=sp.Matrix(rows);ns=M.nullspace()
    if not ns:return set()
    # scale every rational null vector to integers exactly
    nsi=[]
    for nv in ns:
        den=1
        for x in nv:den=sp.lcm(den,sp.denom(x))
        nsi.append(np.array([int(x*den) for x in nv],dtype=np.int64))
    mons=[]
    for a,b in combinations(segs,2):mons.append((a,b))
    for a in segs:mons.append((a,a))
    E=np.zeros((len(mons),len(segs)),dtype=np.int64)
    for k,mon in enumerate(mons):E[k,ix[mon[0]]]+=1;E[k,ix[mon[1]]]+=1
    out=set()
    for i,j in combinations(range(len(mons)),2):
        v=E[i]-E[j]
        if all(int(v@nv)==0 for nv in nsi):out.add(tuple(sorted([mons[i],mons[j]])))
    return out


def multiplicative_linear_eq_trivial(scanconds,hit,n):
    """Linear algebra over product monomials: if ZX-ZY is in the span of input/Ptolemy
    product equations, cancelling nonzero Z proves X=Y. Detects one-step Ptolemy subtraction."""
    if hit[0]!='veq':return False
    import sympy as sp
    V=VALL[:n];segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    def mon(a,b):return tuple(sorted([canonical_seg(*a),canonical_seg(*b)]))
    mons=set();raw=[]
    for c in scanconds:
        terms=[]
        if c[0]=='ptol':terms=[(1,c[1],c[2]),(1,c[3],c[4]),(-1,c[5],c[6])]
        elif c[0]=='prod':terms=[(1,c[1],c[2]),(-1,c[3],c[4])]
        else:continue
        row={}
        for sg,a,b in terms:
            m=mon(a,b);mons.add(m);row[m]=row.get(m,0)+sg
        raw.append(row)
    if not raw:return False
    mons=sorted(mons);ix={m:i for i,m in enumerate(mons)}
    M=sp.Matrix([[r.get(m,0) for m in mons] for r in raw])
    base=M.rank()
    x,y=canonical_seg(*hit[1]),canonical_seg(*hit[2])
    for z in segs:
        if z==x and z==y:continue
        vec=[0]*len(mons)
        for sg,m in [(1,mon(z,x)),(-1,mon(z,y))]:
            if m not in ix:
                ix[m]=len(mons);mons.append(m);vec.append(0);M=M.col_join(sp.zeros(1,1)) if False else M
            vec[ix[m]]+=sg
        # missing monomials cannot be consequences without introducing new variables, so skip if absent originally
        if len(vec)!=M.cols:continue
        if M.vstack(M,sp.Matrix([vec])).rank()==base:return True
    return False


def cyclic_equal_chord_anglekeys(cycquads,inputkeys,n):
    """Equal chords in an explicit cyclic quadruple imply equal adjacent inscribed angles
    when both are viewed from the fourth point of the quadruple. In convex position those
    angles are adjacent parts of one angle, so the supplementary alternative is impossible."""
    out=set()
    for q in cycquads:
        qs=list(q)
        for v in qs:
            rem=[x for x in qs if x!=v]
            for (a,b),(c,d) in [((rem[0],rem[1]),(rem[1],rem[2]))]:
                s1=canonical_seg(a,b);s2=canonical_seg(c,d)
                if canonical_seg(*s1)==canonical_seg(*s2):continue
                key=tuple(sorted([s1,s2]))
                if key in inputkeys:
                    a1=canonical_angle(a+v+b);a2=canonical_angle(c+v+d)
                    if a1!=a2:out.add(tuple(sorted([a1,a2])))
    return out


def input_tangent_lines(inputanglekeys,basequads,n):
    """Detect vertex lines forced tangent to an explicit cyclic circle by tangent-chord
    angle equality. Because the tangent is treated as an unoriented line, either alternate
    segment angle may be used safely for this artifact filter."""
    V=VALL[:n];out=set()
    for q0 in basequads:
        q=list(q0)
        for b in q:
            for u in q:
                if u==b:continue
                chordverts=[w for w in q if w not in (b,u)]
                for d in V:
                    if d in (b,u):continue
                    # tangent candidate bd, tested through angle dbu/u bd at b
                    ta=canonical_angle(d+b+u)
                    for w in chordverts:
                        ia=canonical_angle(u+w+b) if False else canonical_angle(b+w+u)
                        # inscribed angle subtending chord bu at w has endpoints b,u
                        ia=canonical_angle(b+w+u)
                        if tuple(sorted([ta,ia])) in inputanglekeys:
                            out.add((canonical_seg(b,d),b,''.join(sorted(q))))
    return out

def tangent_reim_concyc_trivial(hit,inputanglekeys,basequads,n):
    """Reim/tangent complete-quadrilateral collapse: X,Y lie on a tangent to a cyclic circle,
    their other parent lines are two chained chords PR and RS, and the claimed circle is X,Y,P,S."""
    if hit[0]!='concyc':return False
    try:o1,o2=hit[1].split(',')
    except Exception:return False
    if not (o1.startswith('X') and o2.startswith('X')):return False
    l1=parse_xobject(o1);l2=parse_xobject(o2)
    if not l1 or not l2:return False
    common=set(l1)&set(l2)
    if len(common)!=1:return False
    tangents=input_tangent_lines(inputanglekeys,basequads,n)
    if not any(t[0] in common for t in tangents):return False
    other1=(set(l1)-common);other2=(set(l2)-common)
    if len(other1)!=1 or len(other2)!=1:return False
    c1=next(iter(other1));c2=next(iter(other2))
    shared=set(c1)&set(c2)
    if len(shared)!=1:return False
    r=next(iter(shared));p=(set(c1)-{r}).pop();s=(set(c2)-{r}).pop()
    if ''.join(sorted(hit[2]))!=''.join(sorted(p+s)):return False
    # all three chain vertices must lie on the tangent circle matched above
    for ln,b,q in tangents:
        if ln in common and set([p,r,s])<=set(q):return True
    return False


def parallel_alternate_angle_trivial(scanconds,hit,n):
    """Sound static alternate-interior-angle converse in convex hull order. For a transversal
    pq, endpoints of the two target lines lying in opposite boundary chains give a genuine
    Z-angle pair; input-implied equality then forces parallelism."""
    if hit[0]!='vpara':return False
    V=VALL[:n];l1=''.join(sorted(hit[1]));l2=''.join(sorted(hit[2]))
    if len(set(l1+l2))<4:return False
    def split_chain(p,q):
        ip,iq=V.index(p),V.index(q);chain1=[];cur=(ip+1)%n
        while cur!=iq:chain1.append(V[cur]);cur=(cur+1)%n
        chain2=[];cur=(iq+1)%n
        while cur!=ip:chain2.append(V[cur]);cur=(cur+1)%n
        return set(chain1),set(chain2)
    for a,b in [l1,l2]:pass
    u,v=l1[0],l1[1];x,y=l2[0],l2[1]
    for p,o1 in [(u,v),(v,u)]:
        for q,o2 in [(x,y),(y,x)]:
            if p==q or len({p,q,o1,o2})<4:continue
            c1,c2=split_chain(p,q)
            if not ((o1 in c1 and o2 in c2) or (o1 in c2 and o2 in c1)):continue
            ang1=canonical_angle(o1+p+q);ang2=canonical_angle(p+q+o2)
            if input_implies_angle_equality(scanconds,ang1,ang2):return True
    return False


def cyclic_diagonal_midpoint_trivial(hit,scanconds,basequads):
    """In a cyclic quadruple q0q1q2q3 with X=q0q2∩q1q3,
    q0X/Xq2=(q0q1·q0q3)/(q2q1·q2q3) by sine-rule intersecting cevians.
    Hence an input equality of those products makes X the midpoint trivially."""
    if hit[0]!='mid':return False
    pr=parse_xobject(hit[1])
    if not pr:return False
    lines={''.join(sorted(x)) for x in pr};target=''.join(sorted(hit[2]))
    if target not in lines:return False
    def mon(x,y):return tuple(sorted([canonical_seg(x,y) if len(x)==1 and len(y)==1 else x,y])) if False else tuple(sorted([x,y]))
    prods=set()
    for c in scanconds:
        if c[0]=='prod':
            prods.add(tuple(sorted([tuple(sorted([canonical_seg(*c[1]),canonical_seg(*c[2])])),tuple(sorted([canonical_seg(*c[3]),canonical_seg(*c[4])]))])))
    for q0 in basequads:
        q=list(q0)
        if len(q)!=4:continue
        diags=[tuple(sorted([q[0]+q[2]])),tuple(sorted([q[1]+q[3]]))]
        d1=''.join(diags[0]);d2=''.join(diags[1])
        if lines!={d1,d2} or target!=d1:continue
        a,c=q[0],q[2];b,e=q[1],q[3]
        mnum=tuple(sorted([canonical_seg(a,b),canonical_seg(a,e)]))
        mden=tuple(sorted([canonical_seg(c,b),canonical_seg(c,e)]))
        if tuple(sorted([mnum,mden])) in prods:return True
    return False


def circumcenter_isosceles_connector_trivial(hit,scanconds,basequads,n):
    """If X is forced onto the perpendicular bisector of uv by equality of the two base
    angles of triangle Xuv (read along its parent lines), then XO is perpendicular to uv
    for every circumcenter O of a triangle through u,v."""
    if hit[0]!='perp' or ',' not in str(hit[1]):return False
    try:xnm,onm=hit[1].split(',',1)
    except:return False
    if ',' in onm:return False
    if not xnm.startswith('X') or not onm.startswith('O'):return False
    uv=''.join(sorted(hit[2]));u,v=uv[0],uv[1]
    eff=cyclic_center_effective(onm,basequads) or set(onm[1:])
    if u not in eff or v not in eff:return False
    pr=parse_xobject(xnm)
    if not pr:return False
    lines=pr
    lu=[ln for ln in lines if u in ln];lv=[ln for ln in lines if v in ln]
    if len(lu)!=1 or len(lv)!=1 or lu[0]==lv[0]:return False
    lu,lv=lu[0],lv[0]
    au=(set(lu)-{u}).pop();bv=(set(lv)-{v}).pop()
    # angles at u and v of triangle Xuv, with X replaced along its parent lines
    a1=canonical_angle(au+u+v);a2=canonical_angle(u+v+bv)
    if input_implies_angle_equality(scanconds,a1,a2):return True
    return False


def cyclic_inscribed_chord_equalities(cycquads,inputanglekeys,n):
    """Equal Euclidean inscribed angles in one cyclic quadruple subtend equal chords.
    This is rigorous even across supplementary arcs because chord length is 2R sin(angle)."""
    out=set()
    for a1,a2 in inputanglekeys:
        for q in cycquads:
            qs=set(q)
            if len(set(a1)|set(a2))<4:continue
            if not (set(a1)<=qs and set(a2)<=qs):continue
            c1=canonical_seg(a1[0],a1[2]);c2=canonical_seg(a2[0],a2[2])
            if c1!=c2:out.add(tuple(sorted([c1,c2])))
    return out


def persistent_x_on_vertex_circles(inst,n):
    """Constructed intersections lying on circumcircles of vertex triples in every instance."""
    if not inst:return set()
    from miner3 import buildX,circle3
    V=VALL[:n];worlds=[]
    for P in inst:
        Xs,_=buildX(P,n);cur=set()
        for nm,x in Xs.items():
            if not nm.startswith('X'):continue
            for ids in combinations(range(n),3):
                tri=''.join(V[i] for i in ids)
                cc,r=circle3(P[ids[0]],P[ids[1]],P[ids[2]])
                if cc is not None and r>0.03 and abs(np.linalg.norm(x-cc)-r)<1e-9*max(1.0,r):
                    cur.add((nm,tri))
        worlds.append(cur)
    return set.intersection(*worlds) if worlds else set()

def radius_after_hidden_cyclicity_trivial(hit,xoncirc):
    """If an intersection X is already on the circumcircle whose center is O, then OX is a
    radius. Perpendicularity/parallelism claims for OX reduce to immediate tangent-chord facts
    once the cyclicity is exposed, so they are unsafe scan noise unless mined as cyclicity itself."""
    if hit[0] not in ('perp','para') or len(hit)<3 or ',' not in str(hit[1]):return False
    parts=str(hit[1]).split(',')
    if len(parts)!=2:return False
    for xnm,onm in [(parts[0],parts[1]),(parts[1],parts[0])]:
        if xnm.startswith('X') and onm.startswith('O') and len(onm)>=4:
            tri=''.join(sorted(onm[1:]))
            if (xnm,tri) in xoncirc:return True
    return False


def gpu_worker(wid,n,nfams,k,seed,batch=768):
    rng=np.random.RandomState(seed+wid*9173)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    torch.set_grad_enabled(True)
    for f in range(nfams):
        conds=rand_gpu_conds(rng,n,k)
        if conds is None: continue
        if any(c[0]=='areasum' and universal_area_relation([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)],n) for c in conds):continue
        if any(hidden_parallel_areasum(c,n) is not None for c in conds):
            print('g6w%d-f%d-n%d'%(wid,f,n),'hidden-parallel-areasum',flush=True);continue
        if any(affine_rank2_areasum(c,n) for c in conds):
            print('g6w%d-f%d-n%d'%(wid,f,n),'affine-rank2-areasum',flush=True);continue
        if linear_area_hidden_parallel_equalities(conds,n):
            print('g6w%d-f%d-n%d'%(wid,f,n),'linear-area-hidden-parallel',sorted(linear_area_hidden_parallel_equalities(conds,n)),flush=True);continue
        if linear_area_hidden_midpoint_equalities(conds,n):
            print('g6w%d-f%d-n%d'%(wid,f,n),'linear-area-hidden-midpoint',sorted(linear_area_hidden_midpoint_equalities(conds,n)),flush=True);continue
        tag='g6w%d-f%d-n%d'%(wid,f,n)
        try:
            z0=seeds_torch(batch,n,rng,device)
            z,mx=lm_solve(conds,n,z0)
            good=(mx<2e-7).detach().cpu().numpy()
            zz=z.detach().cpu().numpy()
            raw=[]
            for q in np.where(good)[0]:
                P0=unpack(zz[q],n)
                if not convex_hull_order(P0,n): continue
                if degenerate(P0,n): continue
                if min(np.linalg.norm(P0[i]-P0[j]) for i in range(n) for j in range(i+1,n))<0.08: continue
                if np.linalg.norm(P0).max()>80: continue
                raw.append(P0)
                if len(raw)>=60: break
            cands=[]
            for P0 in greedy_diverse(raw,12):
                P=refine_cpu(P0,conds,n)
                if P is not None and convex_hull_order(P,n) and not degenerate(P,n): cands.append(P)
            inst=greedy_diverse(cands,8)
        except Exception as ex:
            print(tag,'gpu-error',repr(ex),flush=True);continue
        if len(inst)<8:
            print(tag,'underdet',len(inst),flush=True);continue
        symct=sum(1 for P in inst if symmetry_axis(P,n))
        if symct>=len(inst)-1:
            print(tag,'symmetric-degenerate',flush=True);continue
        flat=np.array([P.flatten() for P in inst])
        if flat.std(axis=0).mean()<0.02:
            print(tag,'discrete-lowdim',flush=True);continue
        inputkeys,inputanglekeys,eqclasses,trivialquads=input_keys_and_filters(conds,n)
        if trivialquads:
            print(tag,'cyclic-input-trivial',sorted(trivialquads),flush=True);continue
        axes0=forced_reflection_axes(conds,n)
        if axes0:print(tag,'forced-reflection-axis',axes0,flush=True);continue
        if forced_isosceles_trapezoids(conds,n):
            print(tag,'forced-isosceles-trapezoid',forced_isosceles_trapezoids(conds,n),flush=True);continue
        impeq,augconds=implied_equalities_metric(conds,n)
        axes=forced_reflection_axes(augconds,n)
        if axes:print(tag,'forced-reflection-axis',axes,flush=True);continue
        eqtris=forced_equilateral_triangles(augconds,n)
        if eqtris:print(tag,'forced-equilateral',eqtris,flush=True);continue
        if equal_side_chain_trivial(augconds,n):print(tag,'equal-side-chain-collapse',flush=True);continue
        if equichain_product_trivial(augconds,n):print(tag,'equichain-product-collapse',flush=True);continue
        basequads=expected_cyclic_closure_gpu({''.join(sorted(c[1])) for c in conds if c[0]=='cyc4'})
        scanconds=list(augconds)
        for q in sorted(basequads):
            scanconds.append(('ptol',q[0]+q[1],q[2]+q[3],q[1]+q[2],q[0]+q[3],q[0]+q[2],q[1]+q[3]))
            for ak in sorted(cyc_quad_anglekeys_gpu(q)):scanconds.append(('ang',ak[0],ak[1]))
        for _ak in sorted(cyclic_fan_triangle_anglekeys(scanconds,basequads,n)):
            scanconds.append(('ang',_ak[0],_ak[1]))
        scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
        chordseqs=cyclic_inscribed_chord_equalities(basequads,scaninputanglekeys,n)
        if chordseqs:
            for ep in sorted(chordseqs):scanconds.append(('eq',ep[0],ep[1]))
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
        chordangkeys=cyclic_equal_chord_anglekeys(basequads,scaninputkeys,n)
        if chordangkeys:
            for ak in sorted(chordangkeys):scanconds.append(('ang',ak[0],ak[1]))
            scaninputkeys,scaninputanglekeys,scaneqclasses,scantrivialquads=input_keys_and_filters(scanconds,n)
        for m1,m2 in sorted(pure_multiplicative_log_equalities(scanconds,n)):
            scanconds.append(('prod',m1[0],m1[1],m2[0],m2[1]))
        if scantrivialquads-basequads:print(tag,'cyclic-input-trivial',sorted(scantrivialquads-basequads),flush=True);continue
        vworlds=[vertex_relations(P,n,scaninputkeys,scaneqclasses) for P in inst]
        vcommon=set.intersection(*vworlds)
        inputprodkeys=canon_products({prodkey4(c[1],c[2],c[3],c[4]) for c in scanconds if c[0]=='prod'},scaninputkeys)
        inputsumkeys={canon_sum_key((tuple(sorted([c[1],c[2]])),tuple(sorted([c[3],c[4]]))),scaninputkeys) for c in conds if c[0]=='sum'}
        inputsumkeys={tuple(sorted(x)) for x in inputsumkeys}
        inputareakeys={tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='area'}
        inputprod3keys={canon_prod3_key((c[1],c[2],c[3]),(c[4],c[5],c[6]),scaninputkeys) for c in conds if c[0]=='prod3'}
        inputareasumkeys={canon_areasum_key((c[1],c[2]),(c[3],c[4])) for c in conds if c[0]=='areasum'}
        inputptolkeys={canon_ptol_key((c[1],c[2]),(c[3],c[4]),(c[5],c[6]),scaninputkeys) for c in conds if c[0]=='ptol'}
        for c in conds:
            if c[0]=='cyc4':
                q=c[1]
                inputptolkeys.add(canon_ptol_key((q[0]+q[1],q[2]+q[3]),(q[1]+q[2],q[0]+q[3]),(q[0]+q[2],q[1]+q[3]),scaninputkeys))
        aworlds=[vertex_angle_concyc(P,n,scaninputanglekeys,scantrivialquads)|vertex_product_relations(P,n,inputprodkeys,scaninputkeys)|vertex_area_sum_relations(P,n,inputsumkeys,inputareakeys,scaninputkeys)|vertex_prod3_relations(P,n,inputprod3keys,scaninputkeys)|vertex_ptol_relations(P,n,inputptolkeys,scaninputkeys)|vertex_areasum_relations(P,n,inputareasumkeys) for P in inst]
        acommon=set.intersection(*aworlds)
        oworlds=[scan3_fast(P,n) for P in inst]
        ocommon=set.intersection(*oworlds)
        xmap=isosceles_x_map(scaninputanglekeys)
        cmap=circumcenter_vertex_coincidences(eqclasses,n)
        xoncirc=persistent_x_on_vertex_circles(inst,n)
        suppseeds=set()
        for c0 in conds:
            if c0[0]=='cyc4':suppseeds |= cyc_quad_suppkeys_gpu(c0[1])
        anglefind,angsuppkeys=angle_eq_supp_closure(scaninputanglekeys,suppseeds)
        ocommon={h for h in ocommon if not object_hit_input_trivial(h,xmap,scaninputanglekeys) and not line_hit_input_trivial(h,scaninputkeys,scaninputanglekeys,n) and not hit_uses_center_coincidence(h,cmap) and not radius_after_hidden_cyclicity_trivial(h,xoncirc) and not xoncirc_angle_chase_trivial(h,anglefind,angsuppkeys,basequads) and not xoncirc_directed_angle_chase_trivial(scanconds,basequads,h,n) and not vertex_concyc_angle_chase_trivial(h,anglefind,angsuppkeys) and not ang2_perp_bisector_linecoin_trivial(scanconds,h,anglefind,angsuppkeys) and not connector_direction_input_trivial(h,scanconds,n) and not tangent_reim_concyc_trivial(h,scaninputanglekeys,basequads,n) and not cyclic_diagonal_midpoint_trivial(h,scanconds,basequads) and not circumcenter_isosceles_connector_trivial(h,scanconds,basequads,n)}
        vcommon={h for h in vcommon if not veq_sum_trivial(h,augconds,scaneqclasses)}
        if sum_difference_collapse(augconds,vcommon,scaneqclasses):print(tag,'sum-difference-collapse',flush=True);continue
        if structural_simple_collapse(vcommon):print(tag,'structural-simple-collapse',flush=True);continue
        if angle_cluster_collapse(acommon):print(tag,'angle-cluster-collapse',flush=True);continue
        simaps=aa_similarity_maps(conds,n)
        acommon={h for h in acommon if not vprod_similarity_trivial(h,simaps) and not angle_subtraction_trivial(scanconds,h) and not (h[0]=='vang' and (input_implies_angle_equality(scanconds,h[1],h[2]) or fan_angle_linear_trivial(scanconds,h[1],h[2],n))) and not ang2_bisector_trivial(conds,h) and not area_product_angle_trivial(conds,h) and not area_angle_product_trivial(augconds,h,n) and not (h[0]=='varea' and input_implies_area_equality(conds,h[1],h[2])) and not multiplicative_trivial(scanconds,h,n) and not supplementary_chord_concyc_trivial(scanconds,h,n) and not hidden_parallel_scan_trivial(scanconds,h,n) and not additive_product_trivial(scanconds,h,scaninputkeys) and not additive_sum_trivial(scanconds,h,scaninputkeys) and not additive_area_trivial(scanconds,h,n) and not multiplicative_linear_eq_trivial(scanconds,h,n) and not (additive_product_linear_trivial(scanconds,h,n) or scaled_ptol_multiplicative_trivial(scanconds,h,n)) and not parallel_alternate_angle_trivial(scanconds,h,n)}
        vcommon0=set(vcommon)
        vcommon={h for h in vcommon if not side_angle_collinearity_trivial(scanconds,h,n) and not multiplicative_trivial(scanconds,h,n) and not supplementary_chord_concyc_trivial(scanconds,h,n) and not hidden_parallel_scan_trivial(scanconds,h,n) and not additive_product_trivial(scanconds,h,scaninputkeys) and not additive_sum_trivial(scanconds,h,scaninputkeys) and not additive_area_trivial(scanconds,h,n) and not multiplicative_linear_eq_trivial(scanconds,h,n) and not (additive_product_linear_trivial(scanconds,h,n) or scaled_ptol_multiplicative_trivial(scanconds,h,n)) and not parallel_alternate_angle_trivial(scanconds,h,n)}
        ocommon={h for h in ocommon if not concyc_trivial_by_angle_closure(h,acommon,scaninputanglekeys,scanconds)}
        ocommon={h for h in ocommon if not linecoin_bisector_input(h,conds) and not circumcenter_pencil_trivial(scanconds,h,n) and not circumcenter_chord_collinearity_trivial(h) and not cyclic_center_trivial(h,basequads,scanconds,n) and not orthology_product_rotation_trivial(h,scanconds)}
        if len(ocommon)>100:print(tag,'object-explosion',len(ocommon),flush=True);continue
        if vcommon or acommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'AHITS',len(acommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:10]: print('  VHIT',tag,c,flush=True)
            for c in sorted(acommon)[:10]: print('  AHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:10]: print('  OHIT',tag,c,flush=True)
        else:
            print(tag,'barren',flush=True)

if __name__=='__main__':
    gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]) if len(sys.argv)>6 else 768)


def signed_metric_scalar(P,c):
    """Signed multiplicative/additive residual used to detect universal ambient repackagings."""
    import numpy as np
    def L(x):
        a,b=VALL.index(x[0]),VALL.index(x[1]);return float(np.linalg.norm(P[a]-P[b]))
    typ=c[0]
    if typ in ('vprod','prod'):
        z=c[1]+c[2] if typ=='vprod' else ''.join(c[1:3])+''.join(c[3:5])
    if typ=='vprod':return float(np.log((L(c[1][0])*L(c[1][1]))/max(1e-300,L(c[2][0])*L(c[2][1]))))
    if typ=='prod':return float(np.log((L(c[1])*L(c[2]))/max(1e-300,L(c[3])*L(c[4]))))
    if typ=='vprod3':return float(np.log((L(c[1][0])*L(c[1][1])*L(c[1][2]))/max(1e-300,L(c[2][0])*L(c[2][1])*L(c[2][2]))))
    if typ=='prod3':return float(np.log((L(c[1])*L(c[2])*L(c[3]))/max(1e-300,L(c[4])*L(c[5])*L(c[6]))))
    if typ=='veq':return float(np.log(L(c[1])/max(1e-300,L(c[2]))))
    if typ=='eq':return float(np.log(L(c[1])/max(1e-300,L(c[2]))))
    if typ=='vsum':return float(L(c[1][0])+L(c[1][1])-L(c[2][0])-L(c[2][1]))
    if typ=='sum':return float(L(c[1])+L(c[2])-L(c[3])-L(c[4]))
    if typ=='vptol':return float(L(c[1][0])*L(c[1][1])+L(c[2][0])*L(c[2][1])-L(c[3][0])*L(c[3][1]))
    if typ=='ptol':return float(L(c[1])*L(c[2])+L(c[3])*L(c[4])-L(c[5])*L(c[6]))
    return None

def ambient_ratio_repackaging(inst,ci,th):
    """On unconstrained ambient instances, reject when input/output scalar residuals
    are proportional (including ratio equality for multiplicative conditions)."""
    xs=[];ys=[]
    for P in inst:
        x=signed_metric_scalar(P,ci);y=signed_metric_scalar(P,th)
        if x is None or y is None or not np.isfinite(x) or not np.isfinite(y):return False
        xs.append(x);ys.append(y)
    if len(xs)<4:return False
    xs=np.array(xs);ys=np.array(ys)
    if np.max(np.abs(xs))<1e-9 or np.max(np.abs(ys))<1e-9:return True
    good=np.abs(xs)>max(1e-8,0.03*np.max(np.abs(xs)))
    if np.sum(good)<4:return False
    rr=ys[good]/xs[good]
    if np.all(np.isfinite(rr)) and abs(np.mean(rr))>1e-9 and float(np.std(rr)/abs(np.mean(rr)))<0.025:
        return True
    return False

def lengthsum_linear_trivial(scanconds,hit):
    """Exact linear algebra in length-sum equations. If a scanned two-sum equality is a
    rational linear combination of input sum/eq equations, it is only a substitution artifact."""
    if hit[0]!='vsum':return False
    import sympy as sp
    mons=set();rows=[]
    def addrow(parts):
        row={}
        for sg,s in parts:
            ss=''.join(sorted(s));mons.add(ss);row[ss]=row.get(ss,0)+sg
        rows.append(row)
    for c in scanconds:
        if c[0]=='sum':addrow([(1,c[1]),(1,c[2]),(-1,c[3]),(-1,c[4])])
        elif c[0]=='eq':addrow([(1,c[1]),(-1,c[2])])
    if not rows:return False
    trow={}
    for sg,s in [(1,hit[1][0]),(1,hit[1][1]),(-1,hit[2][0]),(-1,hit[2][1])]:
        ss=''.join(sorted(s));mons.add(ss);trow[ss]=trow.get(ss,0)+sg
    mons=sorted(mons)
    M=sp.Matrix([[r.get(m,0) for m in mons] for r in rows])
    vec=[trow.get(m,0) for m in mons]
    return M.rank()==M.vstack(M,sp.Matrix([vec])).rank()

def shared_base_sas_product_trivial(c,n):
    """Detect the two-line SAS similarity repackaging in two triangles sharing a base.
    If apexes P,Q are on the same side/arc of base UV and a product equality uses the
    four lateral sides PU,PV,QU,QV with one side from each triangle in every monomial,
    then the shared base forces similarity scale one. In a cyclic quadruple the relevant
    angles at P,Q are equal. Requires the four vertices to be known concyclic."""
    if c[0]!='prod':return False
    ss=[''.join(sorted(x)) for x in c[1:5]]
    if len(set(ss))<4:return False
    verts=sorted(set(''.join(ss)))
    if len(verts)!=4:return False
    V=VALL[:n]
    for u,v in combinations(verts,2):
        rem=[x for x in verts if x not in (u,v)]
        if len(rem)!=2:continue
        p,q=rem
        if not same_side_of_line(u+v,p,q,n):continue
        need={''.join(sorted(x)) for x in [p+u,p+v,q+u,q+v]}
        if set(ss)!=need:continue
        def inc(s,z):return z in s
        ok=True
        for mono in [set(ss[:2]),set(ss[2:])]:
            if sum(inc(s,p) for s in mono)!=1 or sum(inc(s,q) for s in mono)!=1:ok=False
        if ok:return True
    return False

def sas_product_in_cyclic_quads(c,basequads,n):
    if not shared_base_sas_product_trivial(c,n):return False
    verts=set(''.join(c[1:5]))
    return any(verts<=set(q) for q in basequads)
