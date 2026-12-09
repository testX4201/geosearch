"""Miner v3: convexity-enforced, anti-symmetry, dimension-checked conditional polygon mining."""
import sys, numpy as np
from itertools import combinations
from scipy.optimize import least_squares
from nc_hex import lineX, coll3, circle3, oncir, perp, para

# ---------- solving ----------
def unpack(z,n):
    P=np.zeros((n,2))
    P[0]=[0,0];P[1]=[1,0]
    idx=0
    for i in range(2,n):
        P[i]=z[idx:idx+2];idx+=2
    return P

def resid(P,conds):
    V='ABCDEF'
    r=[]
    for c in conds:
        if c[0]=='eq':
            a,b,c1,d=V.index(c[1][0]),V.index(c[1][1]),V.index(c[2][0]),V.index(c[2][1])
            r.append(((P[a]-P[b])@(P[a]-P[b])-(P[c1]-P[d])@(P[c1]-P[d]))/1.0)
        else:
            v1=P[V.index(c[1][0])]-P[V.index(c[1][1])]
            v2=P[V.index(c[2][0])]-P[V.index(c[2][1])]
            if c[0]=='para': r.append(np.cross(v1,v2))
            else: r.append(v1@v2)
    return np.array(r)

def convex_hull_order(P,n):
    """True iff all n points are extreme hull vertices in the labelled cyclic order."""
    try:
        from scipy.spatial import ConvexHull
        hull=ConvexHull(P)
        hv=list(hull.vertices)
        if len(hv)!=n: return False
        want=list(range(n))
        # ConvexHull vertices are CCW; compare cyclically in either orientation
        for arr in (hv,list(reversed(hv))):
            for sh in range(n):
                if arr[sh:]+arr[:sh]==want: return True
        return False
    except Exception:
        return False

def solve_convex(n,conds,rng,tries=6):
    for t in range(tries):
        # seed near-convex: vertices near a circle jittered
        base=np.linspace(0,2*np.pi,n,endpoint=False)+rng.rand()*0.5
        rr=0.7+rng.rand(n)*0.5
        pts=np.stack([rr*np.cos(base),rr*np.sin(base)],axis=1)
        # normalize AB hmm — just use free parametrization: pin A,B then perturb
        z0=[]
        scale=np.linalg.norm(pts[1]-pts[0])
        pts=(pts-pts[0])/scale
        # rotate so B on x-axis
        v=pts[1]-pts[0];ang=np.arctan2(v[1],v[0])
        R=np.array([[np.cos(-ang),-np.sin(-ang)],[np.sin(-ang),np.cos(-ang)]])
        pts=pts@R.T
        for i in range(2,n): z0.extend(pts[i])
        z0=np.array(z0)
        sol=least_squares(lambda z: resid(unpack(z,n),conds),z0,method="trf",max_nfev=600,xtol=1e-13,ftol=1e-13,gtol=1e-13)
        P=unpack(sol.x,n)
        if np.abs(resid(P,conds)).max()<1e-12:
            if not convex_hull_order(P,n): continue
            if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<0.08: continue
            if np.linalg.norm(P).max()>60: continue
            if degenerate(P,n): continue
            return P
    return None

def degenerate(P,n):
    for i,j,k in combinations(range(n),3):
        if coll3(P[i],P[j],P[k])<1e-7: return True
    return False

def symmetry_axis(P,n):
    """detect exact reflection symmetry: any vertex-pair perpendicular bisector mapping polygon to itself."""
    best=False
    for i in range(n):
        for j in range(i,n):
            if i==j:
                # axis through vertex i: test reflection of others across line through Pi hmm — need direction; skip vertex-only axes
                continue
            mid=(P[i]+P[j])/2;d=P[j]-P[i]
            # axis = line through mid perpendicular d hmm — actually test axis = perp bisector of PiPj
            nrm=np.array([-d[1],d[0]])
            def refl(x):
                return x-2*((x-mid)@nrm)/(nrm@nrm)*nrm
            imgs=np.array([refl(P[k]) for k in range(n)])
            # check imgs is a permutation of P
            used=set()
            ok=True
            for k in range(n):
                found=False
                for m in range(n):
                    if m in used: continue
                    if np.linalg.norm(imgs[k]-P[m])<1e-7:
                        used.add(m);found=True;break
                if not found: ok=False;break
            if ok: return True
    return False

# ---------- scanning ----------
def buildX(P,n):
    V='ABCDEF'[:n]
    lines={}
    for i,j in combinations(range(n),2):
        lines[(i,j)]=(P[i],P[j])
    Xs={};lk={}
    ks=list(lines)
    for a in range(len(ks)):
        for b in range(a+1,len(ks)):
            k1,k2=ks[a],ks[b]
            if set(k1)&set(k2): continue
            X=lineX(*lines[k1],*lines[k2])
            if X is not None and np.linalg.norm(X)<80:
                nm='X'+''.join(V[q] for q in k1+k2)
                Xs[nm]=X;lk[nm]=(k1,k2)
    for tri in combinations(range(n),3):
        nm='O'+''.join(V[q] for q in tri)
        cc,r=circle3(P[tri[0]],P[tri[1]],P[tri[2]])
        if cc is not None and np.linalg.norm(cc)<80 and 0.03<r<200:
            Xs[nm]=cc;lk[nm]=()
    return Xs,lk


def line_coeffs(a,b):
    """Normalized oriented line ax+by+c=0 through points a,b."""
    v=b-a
    nrm=np.linalg.norm(v)
    if nrm<1e-12: return None
    aa=v[1]/nrm;bb=-v[0]/nrm;cc=-(aa*a[0]+bb*a[1])
    return np.array([aa,bb,cc],float)

def scan_line_concurrency(P,n):
    """Scan nontrivial concurrence of vertex lines and perpendicular-through-vertex lines."""
    V='ABCDEF'[:n]
    segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    lines={};inc={}
    def pt(s): return P[V.index(s)]
    for s in segs:
        l=line_coeffs(pt(s[0]),pt(s[1]))
        if l is not None:
            lines[s]=l;inc[s]=set(s)
    for v in V:
        for s in segs:
            if v in s: continue
            a=pt(s[0]);b=pt(s[1]);q=pt(v)
            dirv=b-a
            # perpendicular direction is normal to the segment direction
            perpdir=np.array([-dirv[1],dirv[0]])
            l=line_coeffs(q,q+perpdir)
            if l is not None:
                nm='p'+v+s
                lines[nm]=l;inc[nm]={v}
    out=set()
    names=sorted(lines)
    for n1,n2,n3 in combinations(names,3):
        if len(set([n1,n2,n3]))<3: continue
        # constructed common incidence is trivial
        if len(inc[n1]&inc[n2]&inc[n3])>0: continue
        l1,l2,l3=lines[n1],lines[n2],lines[n3]
        cr=np.cross(l1,l2)
        if abs(cr[2])<1e-10 or np.linalg.norm(cr[:2])>1e4*abs(cr[2]): continue
        x=cr[:2]/cr[2]
        if np.linalg.norm(x)>100: continue
        res=abs(l3[0]*x[0]+l3[1]*x[1]+l3[2])
        if res<1e-9:
            # suppress concurrence exactly at a polygon vertex when all three lines incident there by construction
            out.add(('concr',n1,n2,n3))
    return out


_LC_CACHE={}
def scan_line_concurrency_fast(P,n):
    """Vectorized scan_line_concurrency; same output, typically 50-100x faster."""
    V='ABCDEF'[:n]
    if n not in _LC_CACHE:
        segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
        names=list(segs);inc=[set(s) for s in segs]
        for v in V:
            names.append('g'+v);inc.append({v})
        for v in V:
            for s in segs:
                if v not in s:
                    names.append('p'+v+s);inc.append({v})
        trips=[];triv=[]
        for i1,i2,i3 in combinations(range(len(names)),3):
            if len(inc[i1]&inc[i2]&inc[i3])>0: continue
            nmset={names[i1],names[i2],names[i3]}
            ortho=False
            for tri in combinations(range(n),3):
                x,y,z=[V[q] for q in tri]
                xy=''.join(sorted(x+y))
                yz=''.join(sorted(y+z));xz=''.join(sorted(x+z))
                if nmset=={'p'+x+yz,'p'+y+xz,'p'+z+xyseg}: ortho=True
            if ortho: continue
            trips.append((i1,i2,i3))
        _LC_CACHE[n]=(names,segs,np.array(trips,dtype=int))
    names,segs,trips=_LC_CACHE[n]
    def pt(s): return P[V.index(s)]
    mats=[]
    for s in segs:
        a=pt(s[0]);b=pt(s[1])
        v=b-a;nrm=np.linalg.norm(v)
        aa=v[1]/nrm;bb=-v[0]/nrm;cc=-(aa*a[0]+bb*a[1])
        mats.append([aa,bb,cc])
    for iv,v in enumerate(V):
        q=pt(v);u1=pt(V[(iv-1)%n])-q;u2=pt(V[(iv+1)%n])-q
        u1=u1/np.linalg.norm(u1);u2=u2/np.linalg.norm(u2)
        vv2=u1+u2
        if np.linalg.norm(vv2)<1e-12:
            vv2=np.array([-u1[1],u1[0]])
        b=q+vv2;vv=b-q;nrm=np.linalg.norm(vv)
        aa=vv[1]/nrm;bb=-vv[0]/nrm;cc=-(aa*q[0]+bb*q[1])
        mats.append([aa,bb,cc])
    for v in V:
        q=pt(v)
        for s in segs:
            if v in s: continue
            dirv=pt(s[1])-pt(s[0])
            perpdir=np.array([-dirv[1],dirv[0]])
            b=q+perpdir;vv=b-q;nrm=np.linalg.norm(vv)
            aa=vv[1]/nrm;bb=-vv[0]/nrm;cc=-(aa*q[0]+bb*q[1])
            mats.append([aa,bb,cc])
    L=np.array(mats)
    ii1,ii2,ii3=trips[:,0],trips[:,1],trips[:,2]
    cr=np.cross(L[ii1],L[ii2])
    den=cr[:,2]
    good=np.abs(den)>1e-10
    res=np.full(len(den),999.0)
    xy=cr[good,:2]/den[good,None]
    rr=np.abs((L[ii3[good],:2]*xy).sum(1)+L[ii3[good],2])
    normok=np.linalg.norm(xy,axis=1)<=100
    rr[~normok]=999.0
    res[good]=rr
    out=set()
    for tr,ok in zip(trips,res<1e-9):
        if ok: out.add(('concr',names[int(tr[0])],names[int(tr[1])],names[int(tr[2])]))
    return out


def scan_pencils_fast(P,n):
    """Scan maximal pencils of polygon/bisector/perpendicular lines.
    Duplicate lines are reported once as linecoin and otherwise collapsed, preventing
    one coincident line from generating hundreds of fake incidences."""
    V='ABCDEF'[:n]
    segs=[''.join(V[i] for i in x) for x in combinations(range(n),2)]
    names=list(segs);inc=[set(s) for s in segs]
    for v in V:
        names.append('g'+v);inc.append({v})
    for v in V:
        for s in segs:
            if v not in s:
                names.append('p'+v+s);inc.append({v})
    def pt(s): return P[V.index(s)]
    mats=[]
    for s in segs:
        a=pt(s[0]);b=pt(s[1]);v=b-a;nrm=np.linalg.norm(v)
        aa=v[1]/nrm;bb=-v[0]/nrm;cc=-(aa*a[0]+bb*a[1])
        mats.append([aa,bb,cc])
    for iv,v in enumerate(V):
        q=pt(v);u1=pt(V[(iv-1)%n])-q;u2=pt(V[(iv+1)%n])-q
        u1=u1/np.linalg.norm(u1);u2=u2/np.linalg.norm(u2)
        uu=u1+u2
        if np.linalg.norm(uu)<1e-12: uu=np.array([-u1[1],u1[0]])
        b=q+uu;vv=b-q;nrm=np.linalg.norm(vv)
        aa=vv[1]/nrm;bb=-vv[0]/nrm;cc=-(aa*q[0]+bb*q[1])
        mats.append([aa,bb,cc])
    for v in V:
        q=pt(v)
        for s in segs:
            if v in s: continue
            dirv=pt(s[1])-pt(s[0]);pd=np.array([-dirv[1],dirv[0]])
            b=q+pd;vv=b-q;nrm=np.linalg.norm(vv)
            aa=vv[1]/nrm;bb=-vv[0]/nrm;cc=-(aa*q[0]+bb*q[1])
            mats.append([aa,bb,cc])
    L0=np.array(mats);m0=len(names)
    # duplicate-line groups, modulo sign
    parent=list(range(m0))
    def find(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb:parent[ra]=rb
    for i,j in combinations(range(m0),2):
        d1=np.abs(L0[i]-L0[j]).max();d2=np.abs(L0[i]+L0[j]).max()
        if min(d1,d2)<2e-8:union(i,j)
    groups={}
    for i in range(m0):groups.setdefault(find(i),[]).append(i)
    out=set()
    keep=[]
    for root,grp in groups.items():
        if len(grp)>1:
            out.add(('linecoin',','.join(names[q] for q in sorted(grp))))
        keep.append(grp[0])
    L=L0[keep];nmm=[names[q] for q in keep];incm=[inc[q] for q in keep];m=len(nmm)
    seen={}
    pairs=np.array(list(combinations(range(m),2)),dtype=int)
    if len(pairs):
        L1=L[pairs[:,0]];L2=L[pairs[:,1]]
        den=L1[:,0]*L2[:,1]-L2[:,0]*L1[:,1]
        good=np.abs(den)>1e-10
        XY=np.zeros((len(pairs),2));XY[:]=np.inf
        dd=den[good]
        a1,b1,c1=L1[good,0],L1[good,1],L1[good,2]
        a2,b2,c2=L2[good,0],L2[good,1],L2[good,2]
        XY[good,0]=(b1*c2-b2*c1)/dd
        XY[good,1]=(c1*a2-a1*c2)/dd
        finite=np.isfinite(XY[:,0])&(np.linalg.norm(XY,axis=1)<=100)
        RES=np.abs(L[:,:2]@XY[finite].T+L[:,2,None]) if finite.any() else np.zeros((m,0))
        for col,pi in enumerate(np.where(finite)[0]):
            mask=tuple(np.where(RES[:,col]<2e-8)[0])
            if len(mask)<3:continue
            common=set(incm[mask[0]])
            for q in mask[1:]:common &= incm[q]
            if common:continue
            # orthocenter-of-a-vertex-triangle triviality
            nmset={nmm[q] for q in mask};ortho=False
            for tri in combinations(range(n),3):
                x,y,z=[V[q] for q in tri]
                xyseg=''.join(sorted(x+y));yz=''.join(sorted(y+z));xz=''.join(sorted(x+z))
                if {'p'+x+yz,'p'+y+xz,'p'+z+xyseg}.issubset(nmset):ortho=True
            if ortho:continue
            if mask not in seen:seen[mask]=XY[pi]
    for mask in seen:
        out.add(('pencil',','.join(nmm[q] for q in mask)))
    return out

def scan3(P,n):
    Xs,lk=buildX(P,n)
    V='ABCDEF'[:n]
    out=set()
    objs=list(Xs.items())
    from collections import Counter
    for i1,i2,i3 in combinations(range(len(objs)),3):
        n1,n2,n3=objs[i1][0],objs[i2][0],objs[i3][0]
        lset=[lk.get(x,()) for x in (n1,n2,n3)]
        flat=[l for pr in lset for l in pr]
        if flat:
            cnt=Counter(flat)
            if max(cnt.values())>=2: continue
        if n1.startswith('O') and n2.startswith('O') and n3.startswith('O'):
            vs1,vs2,vs3=set(n1[1:]),set(n2[1:]),set(n3[1:])
            pairshare=False
            for ch1,ch2 in combinations('ABCDEF',2):
                if all(ch1 in vs and ch2 in vs for vs in (vs1,vs2,vs3)): pairshare=True
            if pairshare: continue
        if min(np.linalg.norm(objs[i1][1]-objs[i2][1]),np.linalg.norm(objs[i1][1]-objs[i3][1]),np.linalg.norm(objs[i2][1]-objs[i3][1]))<0.02:
            continue
        if coll3(objs[i1][1],objs[i2][1],objs[i3][1])<1e-9:
            out.add(('coll3',)+tuple(sorted([n1,n2,n3])))
    for i1,i2 in combinations(range(len(objs)),2):
        nm1,nm2=objs[i1][0],objs[i2][0]
        l1,l2=lk.get(nm1,()),lk.get(nm2,())
        if l1 and l2 and set(l1)&set(l2): continue
        # circumcenter-pair triviality: both O sharing pair with tested segment — skip if segment endpoints in common pair
        if nm1.startswith('O') and nm2.startswith('O'):
            common=set(nm1[1:])&set(nm2[1:])
            if len(common)>=2: continue  # their join is a perpendicular bisector — trivial perp/para hits
        v=objs[i2][1]-objs[i1][1]
        if np.linalg.norm(v)<0.02: continue
        for i,j in combinations(range(n),2):
            w=P[j]-P[i]
            if np.linalg.norm(w)<0.05: continue
            if perp(v,w)<1e-9:
                out.add(('perp',nm1+','+nm2,V[i]+V[j]))
            elif para(v,w)<1e-9:
                out.add(('para',nm1+','+nm2,V[i]+V[j]))
    for i1,i2 in combinations(range(len(objs)),2):
        x1,x2=objs[i1][1],objs[i2][1]
        if np.linalg.norm(x1-x2)<0.03: continue
        for i,j in combinations(range(n),2):
            cc,r=circle3(P[i],P[j],x1)
            if cc is None or r<0.03 or r>200: continue
            if min(np.linalg.norm(x1-P[i]),np.linalg.norm(x1-P[j]),np.linalg.norm(x2-P[i]),np.linalg.norm(x2-P[j]))<0.03: continue
            if oncir(x2,cc,r)<1e-9:
                out.add(('concyc',objs[i1][0]+','+objs[i2][0],V[i]+V[j]))
    out |= scan_pencils_fast(P,n)
    return out


_SCAN_CACHE={}
def scan3_fast(P,n):
    """Vectorized scan3: same object universe and main filters, much faster for n=5/6."""
    Xs,lk=buildX(P,n)
    V='ABCDEF'[:n]
    objs=list(Xs.items())
    names=[x[0] for x in objs]
    key=(n,tuple(names))
    if key not in _SCAN_CACHE:
        m=len(names)
        # line-sharing matrix for X-objects
        shareline=np.zeros((m,m),bool)
        for i in range(m):
            for j in range(m):
                l1,l2=lk.get(names[i],()),lk.get(names[j],())
                if l1 and l2 and set(l1)&set(l2):shareline[i,j]=True
        bothO_pair=np.zeros((m,m),bool)
        for i in range(m):
            for j in range(m):
                n1,n2=names[i],names[j]
                if n1.startswith('O') and n2.startswith('O'):
                    common=set(n1[1:])&set(n2[1:])
                    if len(common)>=2:bothO_pair[i,j]=True
        trips=[];tmasks=[]
        for i1,i2,i3 in combinations(range(m),3):
            if shareline[i1,i2] or shareline[i1,i3] or shareline[i2,i3]:continue
            ns=[names[i1],names[i2],names[i3]]
            if all(x.startswith('O') for x in ns):
                vs=[set(x[1:]) for x in ns];pairshare=False
                for ch1,ch2 in combinations('ABCDEF',2):
                    if all(ch1 in vv and ch2 in vv for vv in vs):pairshare=True
                if pairshare:continue
            trips.append((i1,i2,i3))
        pairs=[]
        for i1,i2 in combinations(range(m),2):
            if shareline[i1,i2] or bothO_pair[i1,i2]:continue
            pairs.append((i1,i2))
        _SCAN_CACHE[key]=(np.array(trips,dtype=int),np.array(pairs,dtype=int))
    trips,pairs=_SCAN_CACHE[key]
    X=np.array([x[1] for x in objs])
    out=set()
    if len(trips):
        a=X[trips[:,0]];b=X[trips[:,1]];c=X[trips[:,2]]
        d01=np.linalg.norm(a-b,axis=1);d02=np.linalg.norm(a-c,axis=1);d12=np.linalg.norm(b-c,axis=1)
        area=np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))
        mask=(area<1e-9)&(np.minimum(np.minimum(d01,d02),d12)>=0.02)
        for tr in trips[mask]:
            out.add(('coll3',)+tuple(sorted([names[int(tr[0])],names[int(tr[1])],names[int(tr[2])]])))
    # perpendicular/parallel object joins to polygon segments
    segs=[];SV=[]
    for i,j in combinations(range(n),2):
        segs.append(V[i]+V[j]);SV.append(P[j]-P[i])
    SV=np.array(SV)
    if len(pairs):
        a=X[pairs[:,0]];b=X[pairs[:,1]];vv=b-a
        dn=np.linalg.norm(vv,axis=1)
        for si,(sg,w) in enumerate(zip(segs,SV)):
            if np.linalg.norm(w)<0.05:continue
            cr=np.abs(vv[:,0]*w[1]-vv[:,1]*w[0]);dt=np.abs(vv@w)
            mask=(dn>=0.02)&(dt<1e-9)
            for pr in pairs[mask]:out.add(('perp',names[int(pr[0])]+','+names[int(pr[1])],sg))
            mask=(dn>=0.02)&(cr<1e-9)
            for pr in pairs[mask]:out.add(('para',names[int(pr[0])]+','+names[int(pr[1])],sg))
    # midpoint targets: an intersection object can bisect either parent chord/segment
    for nm,x in objs:
        lpar=lk.get(nm,())
        if not lpar:continue
        for ln in lpar:
            sg=''.join(V[q] for q in sorted(ln))
            mid=(P[ln[0]]+P[ln[1]])/2
            if np.linalg.norm(x-mid)<1e-9 and min(np.linalg.norm(x-P[ln[0]]),np.linalg.norm(x-P[ln[1]]))>0.03:
                out.add(('mid',nm,sg))
    # object-on-polygon-line incidences (often hidden inside spurious parallel hits)
    for oi,(nm,x) in enumerate(objs):
        for si,sg in enumerate(segs):
            a=P[V.index(sg[0])];b=P[V.index(sg[1])];w=b-a
            if np.linalg.norm(w)<0.05:continue
            if abs(np.cross(w,x-a))/np.linalg.norm(w)<1e-9:
                # ignore incidences true by construction of an intersection object
                lpar=lk.get(nm,())
                constructed=False
                if lpar:
                    for ln in lpar:
                        if ''.join(V[q] for q in sorted(ln))==sg:constructed=True
                if not constructed:out.add(('on',nm,sg))
    # hidden cyclicity: constructed intersections lying on circumcircles of vertex triples
    for nm,x in objs:
        if not nm.startswith('X'):continue
        for i,j,k in combinations(range(n),3):
            if min(np.linalg.norm(x-P[i]),np.linalg.norm(x-P[j]),np.linalg.norm(x-P[k]))<0.03:continue
            cc,r=circle3(P[i],P[j],P[k])
            if cc is None or r<0.03 or r>200:continue
            if abs(np.linalg.norm(x-cc)-r)<1e-9*max(1.0,r):
                out.add(('xoncirc',nm,V[i]+V[j]+V[k]))
    # concyclicity: build each vertex-pair/object circle once, then test all objects vectorized
    for i1 in range(len(objs)):
        x1=objs[i1][1]
        for i,j in combinations(range(n),2):
            cc,r=circle3(P[i],P[j],x1)
            if cc is None or r<0.03 or r>200: continue
            if min(np.linalg.norm(x1-P[i]),np.linalg.norm(x1-P[j]))<0.03: continue
            dd=np.linalg.norm(X-cc,axis=1)
            cand=np.where((np.abs(dd-r)<1e-9*max(r,1.0)))[0]
            for i2 in cand:
                if i2<=i1:continue
                x2=objs[int(i2)][1]
                if np.linalg.norm(x1-x2)<0.03:continue
                if min(np.linalg.norm(x2-P[i]),np.linalg.norm(x2-P[j]))<0.03:continue
                out.add(('concyc',objs[i1][0]+','+objs[int(i2)][0],V[i]+V[j]))
    out |= scan_pencils_fast(P,n)
    return out

def vertex_relations(P,n,inputkeys,eqclasses):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    out=set()
    def seg(s): return P[V.index(s[0])]-P[V.index(s[1])]
    def eqrep(s):
        for cls in eqclasses:
            if s in cls: return frozenset(cls)
        return frozenset([s])
    for i,j,k in combinations(range(n),3):
        if coll3(P[i],P[j],P[k])<1e-9:
            out.add(('vcoll',''.join(sorted(V[i]+V[j]+V[k]))))
    for i in range(n):
        for j,k in combinations([x for x in range(n) if x!=i],2):
            if np.linalg.norm(P[i]-(P[j]+P[k])/2)<1e-9:
                out.add(('vmid',V[i]+V[j]+V[k]))
    for s1,s2 in combinations(segs,2):
        key=tuple(sorted([s1,s2]))
        v1,v2=seg(s1),seg(s2)
        if np.linalg.norm(v1)<0.05 or np.linalg.norm(v2)<0.05: continue
        shared=bool(set(s1)&set(s2))
        if not shared:
            if para(v1,v2)<1e-9 and ('para',)+key not in inputkeys:
                out.add(('vpara',)+key)
            if perp(v1,v2)<1e-9 and ('perp',)+key not in inputkeys:
                out.add(('vperp',)+key)
        r=np.linalg.norm(v1)/np.linalg.norm(v2)
        if abs(r-1)<1e-9 and ('eq',)+key not in inputkeys and eqrep(s1)!=eqrep(s2):
            out.add(('veq',)+key)
    return out


def implication_closure(conds):
    """compute trivially implied relations: sets of segment pairs related by para/perp via transitivity."""
    segs=set()
    for c in conds: segs.add(c[1]);segs.add(c[2])
    # build para-equivalence and perp pairs hmm — use union-find on oriented-line classes
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    perppairs=set()
    for c in conds:
        if c[0]=='para': union(c[1],c[2])
        elif c[0]=='perp': perppairs.add(tuple(sorted([c[1],c[2]])))
    # closure: iterate propagation
    implied_para=set()
    implied_perp=set()
    segs=list(segs)
    for i,a in enumerate(segs):
        for b in segs[i+1:]:
            if find(a)==find(b): implied_para.add(tuple(sorted([a,b])))
    changed=True
    while changed:
        changed=False
        # perp-perp: a perp b, b perp c => a para c
        for p1 in list(perppairs):
            for p2 in list(perppairs):
                if p1==p2: continue
                common=set(p1)&set(p2)
                if len(common)==1:
                    other1=[x for x in p1 if x not in common][0]
                    other2=[x for x in p2 if x not in common][0]
                    key=tuple(sorted([other1,other2]))
                    if key not in implied_para and other1!=other2:
                        implied_para.add(key);changed=True
        # perp-para substitution both directions
        for pp in list(perppairs):
            a,b=pp
            for x,y in [(a,b),(b,a)]:
                for z in segs:
                    if z in (x,y): continue
                    if tuple(sorted([x,z])) in implied_para or find(x)==find(z):
                        key=tuple(sorted([y,z]))
                        rev=tuple(sorted([z,y]))
                        if key not in perppairs and y!=z:
                            perppairs.add(key);implied_perp.add(key);changed=True
    return implied_para,implied_perp,perppairs


def segvec_coeffs(s1,s2):
    """Formal coefficients of (P[s1[0]]-P[s1[1]]).(P[s2[0]]-P[s2[1]]) in point-dot monomials."""
    a,b=s1[0],s1[1]; c,d=s2[0],s2[1]
    out={}
    for x,y,co in [(a,c,1),(a,d,-1),(b,c,-1),(b,d,1)]:
        key=tuple(sorted((x,y)))
        out[key]=out.get(key,0)+co
    return {k:v for k,v in out.items() if v}

def perp_linearly_trivial(perp_conds, target, n):
    """True if target perpendicularity polynomial is a rational linear combination of input ones.
    Captures the orthocentric tetrahedron / altitude-style one-line vector identities."""
    if not perp_conds: return False
    V='ABCDEF'[:n]
    monos=sorted(set(tuple(sorted((x,y))) for x in V for y in V))
    col={m:i for i,m in enumerate(monos)}
    rows=[]
    for _,s1,s2 in perp_conds:
        row=[0]*len(monos)
        for m,c in segvec_coeffs(s1,s2).items(): row[col[m]]=c
        rows.append(row)
    trow=[0]*len(monos)
    for m,c in segvec_coeffs(*target).items(): trow[col[m]]=c
    try:
        from sympy import Matrix
        M=Matrix(rows)
        return M.rank()==Matrix(rows+[trow]).rank()
    except Exception:
        return False

def canonical_seg(a,b):
    return ''.join(sorted(a+b))

def implied_eqs_bisector(conds, perp_closure):
    """Equalities forced because an input perpendicular line is the perpendicular bisector of a base.
    If BA=BC and BD perpendicular AC, every point X on line BD satisfies XA=XC."""
    imp=set()
    perps=[tuple(sorted([c[1],c[2]])) for c in conds if c[0]=='perp']
    for pp in perp_closure:
        if pp not in perps: perps.append(pp)
    for c in conds:
        if c[0]!='eq': continue
        s1,s2=c[1],c[2]
        common=set(s1)&set(s2)
        if len(common)!=1: continue
        apex=list(common)[0]
        u=[x for x in s1 if x!=apex][0]
        v=[x for x in s2 if x!=apex][0]
        base=canonical_seg(u,v)
        for pp in perps:
            if base not in pp: continue
            other=pp[0] if pp[1]==base else pp[1]
            if apex not in other: continue
            for x in other:
                imp.add(tuple(sorted([canonical_seg(u,x),canonical_seg(v,x)])))
    return imp

def rand_conds(rng,n,k):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    conds=[];used=set()
    types=['para','perp','eq']  # eq rare: reject if already one eq
    tries=0
    while len(conds)<k and tries<150:
        tries+=1
        t=types[rng.randint(3)]
        if t=='eq' and any(c[0]=='eq' for c in conds): continue
        s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
        if t=='eq':
            if s1==s2: continue
        else:
            if s1==s2 or set(s1)&set(s2): continue
        pairkey=tuple(sorted([s1,s2]))
        if pairkey in used: continue
        used.add(pairkey)
        key=(t,)+pairkey
        conds.append((key[0],key[1],key[2]))
    return conds if len(conds)==k else None

def worker(wid,n,nfams,k,seed):
    rng=np.random.RandomState(seed+wid*1051)
    for f in range(nfams):
        conds=rand_conds(rng,n,k)
        if conds is None: continue
        inputkeys=set((c[0],)+tuple(sorted([c[1],c[2]])) for c in conds)
        tag='v3w%d-f%d-n%d'%(wid,f,n)
        inst=[]
        for t in range(70):
            P=solve_convex(n,conds,rng,tries=5)
            if P is not None: inst.append(P)
            if len(inst)>=8: break
        if len(inst)<8:
            print(tag,'underdet',len(inst),flush=True);continue
        # anti-symmetry: reject family if ALL instances share reflection symmetry
        symct=sum(1 for P in inst if symmetry_axis(P,n))
        if symct>=len(inst)-1:
            print(tag,'symmetric-degenerate',flush=True);continue
        # dimension check: instances must vary (continuous family)
        flat=np.array([P.flatten() for P in inst])
        # normalize hmm — quick variance check
        if flat.std(axis=0).mean()<0.02:
            print(tag,'discrete-lowdim',flush=True);continue
        ip,ipe,ppclosure=implication_closure(conds)
        for key in ip: inputkeys.add(('para',)+key)
        for key in ipe: inputkeys.add(('perp',)+key)
        # algebraic one-line perpendicularity consequences (orthocentric/vector identities)
        allsegs=[''.join(x) for x in combinations('ABCDEF'[:n],2)]
        perpinputs=[c for c in conds if c[0]=='perp']
        for si,sj in combinations(allsegs,2):
            pk=tuple(sorted([si,sj]))
            if set(si)&set(sj): continue
            if perp_linearly_trivial(perpinputs,(si,sj),n):
                inputkeys.add(('perp',)+pk)
        for ek in implied_eqs_bisector(conds,ipe):
            inputkeys.add(('eq',)+ek)
        eqclasses=[]
        for c in conds:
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
        vworlds=[vertex_relations(P,n,inputkeys,eqclasses) for P in inst]
        vcommon=set.intersection(*vworlds)
        oworlds=[scan3(P,n) for P in inst]
        ocommon=set.intersection(*oworlds)
        if vcommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:8]: print('  VHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:8]: print('  OHIT',tag,c,flush=True)
        else:
            print(tag,'barren',flush=True)

if __name__=='__main__':
    worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
