"""B-C-symmetric triangle lane: mixtilinear/ex-mixtilinear incircle objects in triangles
inscribed in unit circle. Scan collinear/concyc with B-C-symmetry filter, funnel method."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, incenter, orthocenter, symmedian_pt, foot, lineX, excenter, symmetric_tuple, randtri
from outer_scan import curvi_all

def norm_tri(rng):
    """random triangle on unit circle, scalene."""
    while True:
        angs=np.sort(rng.rand(3)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.5 or max(gaps)>3.6: continue
        # scalene: arcs all different enough
        if min(abs(gaps[0]-gaps[1]),abs(gaps[1]-gaps[2]),abs(gaps[0]-gaps[2]))<0.3: continue
        def pt(x): return np.array([np.cos(x),np.sin(x)])
        return [pt(a) for a in angs]

def wedge_sols(V,X,Y):
    """circles tangent to lines VX,VY and internally tangent to unit circle — all branches.
    reuses curvi_all algebra by passing lines through 'fake quad': curvi_all forms lines from quad_pts
    diagonals — instead reimplement generic."""
    def lnform(X1,Y1):
        v=Y1-X1
        a=-v[1];b=v[0]
        c=-(a*X1[0]+b*X1[1])
        n=np.hypot(a,b)
        return np.array([a/n,b/n,c/n])
    l1=lnform(V,X);l2=lnform(V,Y)
    out=[]
    for sgn in (1,-1):
        bis=(l1-sgn*l2)
        nrm=np.hypot(bis[0],bis[1])
        if nrm<1e-12: continue
        p0=np.array([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=np.array([-bis[1],bis[0]])/nrm
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        pd=p0@d;p2=p0@p0
        for s2 in (1,-1):
            qa=1-g1*g1
            qb=2*pd+2*s2*g1-2*g0*g1
            qc2=p2-1+2*s2*g0-g0*g0
            if abs(qa)<1e-12:
                if abs(qb)<1e-12: continue
                rts=[-qc2/qb]
            else:
                disc=qb*qb-4*qa*qc2
                if disc<0: continue
                sq=np.sqrt(max(disc,0))
                rts=[(-qb+sq)/(2*qa),(-qb-sq)/(2*qa)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<1e-9 or r>2: continue
                if abs(np.linalg.norm(c)-(1-r))>1e-6: continue
                cn=np.linalg.norm(c)
                tom=c/cn if cn>1e-12 else None
                out.append({'center':c,'r':r,'tOm':tom,'t1':foot(c,V,X),'t2':foot(c,V,Y)})
    return out

def mixtilinear(V,X,Y):
    """A-mixtilinear incircle: internally tangent to unit circle, tangent to segments VX,VY,
    in the angle at V containing the triangle interior — pick solution nearest arc-midpoint of XY opposite."""
    sols=wedge_sols(V,X,Y)
    if not sols: return None,None
    # inner mixtilinear: tangent point on arc XY NOT containing V; outer (ex-): on the other arc
    xymid=(X+Y)/2
    n=np.linalg.norm(xymid)
    if n<1e-9: return None,None
    xymid=xymid/n
    # determine which side contains V
    def d(s,pt): return np.linalg.norm(s['tOm']-pt) if s['tOm'] is not None else 99
    near=min(sols,key=lambda s:d(s,xymid))
    far=min(sols,key=lambda s:d(s,-xymid))
    return near,far

def build_tri_mix_pool(A,B,C):
    p={}
    p['A']=A;p['B']=B;p['C']=C;p['O']=np.array([0.0,0.0])
    p['I']=incenter(A,B,C)
    p['H']=orthocenter(A,B,C)
    p['G']=(A+B+C)/3
    p['K']=symmedian_pt(A,B,C)
    p['N']=(p['O']+p['H'])/2
    for w,nm in (('a','Ia'),('b','Ib'),('c','Ic')):
        p[nm]=excenter(A,B,C,w)
    p['Ma']=(B+C)/2;p['Mb']=(A+C)/2;p['Mc']=(A+B)/2
    p['Ha']=foot(A,B,C);p['Hb']=foot(B,A,C);p['Hc']=foot(C,A,B)
    p['Ta']=foot(p['I'],B,C);p['Tb']=foot(p['I'],A,C);p['Tc']=foot(p['I'],A,B)
    # mixtilinear incircles at each vertex: correct Newton solver
    from mixt import solve_mixt, pick_mixtincircle
    for vtx,(V,X,Y) in {'A':(A,B,C),'B':(B,A,C),'C':(C,A,B)}.items():
        sols=solve_mixt(V,X,Y)
        mi=pick_mixtincircle(sols,V,X,Y)
        if mi is not None:
            cn=np.linalg.norm(mi[:2])
            p['mx'+vtx]=mi[:2]/cn
            p['mc'+vtx]=mi[:2]
            p['mt1'+vtx]=foot(mi[:2],V,X)
            p['mt2'+vtx]=foot(mi[:2],V,Y)
        # other solutions (non-mixtilinear wedge branches) as secondary objects
        others=[s for s in sols if mi is None or np.linalg.norm(s[:2]-mi[:2])>1e-7]
        if others:
            s0=others[0]
            cn0=np.linalg.norm(s0[:2])
            p['ex'+vtx]=s0[:2]/cn0
            p['ec'+vtx]=s0[:2]
            p['et1'+vtx]=foot(s0[:2],V,X)
            p['et2'+vtx]=foot(s0[:2],V,Y)
    # depth-2 chain: lines from mixtilinear touchpoint through I meeting Omega again
    def second_inter(P,Q):
        # second intersection of line PQ with unit circle
        v=Q-P
        # solve |P+t v|^2=1
        aa=v@v;bb=2*P@v;cc=P@P-1
        disc=bb*bb-4*aa*cc
        if disc<0: return None
        sq=np.sqrt(disc)
        for t in [(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]:
            if abs(t)>1e-9:
                return P+t*v
        return None
    for vtx in 'ABC':
        if 'mx'+vtx in p:
            s2=second_inter(p['mx'+vtx],p['I'])
            if s2 is not None: p['mxd'+vtx]=s2
    return {k:v for k,v in p.items() if v is not None and isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<1e4}

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<14:
        q=norm_tri(rng)
        p=build_tri_mix_pool(*q)
        if len(p)>30: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    p0=worlds[0]
    keys=sorted(p0)
    OMEGA_SET=set('ABC')|{'mxA','mxB','mxC','exA','exB','exC','mxdA','mxdB','mxdC'}
    def ocount(qt): return len([k for k in qt if k in OMEGA_SET])
    # collinear symmetric triples
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    print('stage1 coll:',len(cands),flush=True)
    out=[]
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc symmetric quadruples (filter 3+ on omega)
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple(qt): continue
        if ocount(qt)>=3: continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    print('stage1 concyc:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out4.append(('CONCYC',mx,qt))
    print('CONFIRMED concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:25]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
