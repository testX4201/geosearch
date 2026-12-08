"""Bicentric-quadrilateral scan (post-MIX1 mandate, lane: bicentric + nonlinear tangent circles).
Build: A,B,C random on unit circle, D solved for AB+CD=BC+DA (bisection, exact to 1e-15).
Pool: cyclic-world objects (E,F,P,Q, arc midpoints, vertex circumcircles) + tangential-world
(I, contact points KLMN, subtriangle in/excenters/touchpoints) + nonlinear coupled circles.
Relations: collinear triples, concyc quadruples, circle-circle tangencies.
Controls: every hit must FAIL in cyclic-only random quads AND in tangential-only random quads
       (checked in postproc_bicen.py)."""
import numpy as np, time, sys
from itertools import combinations

def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(d)<1e-13: return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return np.array([px,py])
def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def foot(P,X,Y):
    v=Y-X;n2=v@v
    if n2<1e-15: return None
    return X+np.dot(P-X,v)/n2*v
def circle3(p1,p2,p3):
    Z=np.array([[p1[0],p1[1],1],[p2[0],p2[1],1],[p3[0],p3[1],1]])
    if abs(np.linalg.det(Z))<1e-12: return None,None
    rhs=-np.array([p1@p1,p2@p2,p3@p3])
    f,g,h=np.linalg.solve(Z,rhs)
    return np.array([-f/2,-g/2]),np.sqrt(max((f*f+g*g)/4-h,0))
def invInCircle(P,r=1.0):
    d2=P@P
    if d2<1e-13: return None
    return P*r*r/d2

def solveD(alpha,beta,gamma):
    a=beta-alpha;b=gamma-beta
    lo,hi=gamma+0.15,alpha+2*np.pi-0.15
    def f(x):
        return np.sin(a/2)+np.sin((x-gamma)/2)-np.sin(b/2)-np.sin((alpha+2*np.pi-x)/2)
    if f(lo)*f(hi)>0: return None
    for _ in range(90):
        mid=(lo+hi)/2
        if f(lo)*f(mid)<=0: hi=mid
        else: lo=mid
    return (lo+hi)/2

def build_bicen(rng):
    angs3=np.sort(rng.rand(3)*2*np.pi)
    gaps=np.diff(np.concatenate([angs3,[angs3[0]+2*np.pi]]))
    if min(gaps)<0.4: return None
    delta=solveD(*angs3)
    if delta is None: return None
    al,be,ga=angs3
    # gap check for full quad
    allang=np.sort([al,be,ga,delta])
    g2=np.diff(np.concatenate([allang,[allang[0]+2*np.pi]]))
    if min(g2)<0.25: return None
    def pt(x): return np.array([np.cos(x),np.sin(x)])
    # order vertices by angle
    order=np.argsort([al,be,ga,delta])
    pts=[pt(al),pt(be),pt(ga),pt(delta)]
    A,B,C,D=[pts[i] for i in order]
    return build_world(A,B,C,D)

def build_world(A,B,C,D):
    V={'A':A,'B':B,'C':C,'D':D,'O':np.array([0.0,0.0])}
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);P=lineX(A,C,B,D)
    if any(x is None for x in (E,F,P)): return None
    V['E'],V['F'],V['P']=E,F,P
    V['Q']=invInCircle(P)
    if V['Q'] is None: return None
    # incenter of quad (bisector intersection): bisector at A and at C
    def bisect(X,Y,Z):
        v1=(X-Y)/np.linalg.norm(X-Y);v2=(Z-Y)/np.linalg.norm(Z-Y)
        return v1+v2
    bA=bisect(D,A,B);bC=bisect(B,C,D)
    I=lineX(A,A+bA,C,C+bC)
    if I is None: return None
    V['I']=I
    rI=abs(np.cross(B-A,I-A))/np.linalg.norm(B-A)
    V['rI']=rI
    # contact points
    for nm,(X,Y) in {'K':('A','B'),'L':('B','C'),'Mc':('C','D'),'N':('D','A')}.items():
        fp=foot(I,V[X],V[Y])
        if fp is not None: V[nm]=fp
    # arc midpoints of arcs AB,BC,CD,DA (near side relative to the arcs)
    angs={}
    for nm,p in (('A',A),('B',B),('C',C),('D',D)): angs[nm]=np.arctan2(p[1],p[0])
    def arcmid(n1,n2):
        a1,a2=angs[n1],angs[n2]
        while a2<a1: a2+=2*np.pi
        if a2-a1>np.pi: a1,a2=a2,a1+2*np.pi
        m=(a1+a2)/2
        return np.array([np.cos(m),np.sin(m)])
    for nm,(x,y) in {'mAB':('A','B'),'mBC':('B','C'),'mCD':('C','D'),'mDA':('D','A')}.items():
        V[nm]=arcmid(x,y)
    # vertex circumcircles of P-triangles and E,F-triangles
    circs={}
    for tn,(x,y,z) in {'cPAB':('P','A','B'),'cPBC':('P','B','C'),'cPCD':('P','C','D'),'cPDA':('P','D','A'),
                       'cEAD':('E','A','D'),'cEBC':('E','B','C'),'cFAB':('F','A','B'),'cFCD':('F','C','D'),
                       'cABC':('A','B','C'),'cABD':('A','B','D')}.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None: continue
        cc,r=circle3(X,Y,Z)
        if cc is not None:
            V[tn]=cc
            circs[tn]=(cc,r)
    # subtriangle incenters + touchpoints (nondegenerate only)
    tris={'PAB':('P','A','B'),'PBC':('P','B','C'),'PCD':('P','C','D'),'PDA':('P','D','A'),
          'ABC':('A','B','C'),'BCD':('B','C','D'),'CDA':('C','D','A'),'DAB':('D','A','B'),
          'EAD':('E','A','D'),'EBC':('E','B','C'),'FAB':('F','A','B'),'FCD':('F','C','D')}
    for tn,(x,y,z) in tris.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None: continue
        if min(np.linalg.norm(X-Y),np.linalg.norm(Y-Z),np.linalg.norm(X-Z))<1e-8: continue
        ic=incenter(X,Y,Z);V['i'+tn]=ic
        fp=foot(ic,Y,Z)
        if fp is not None: V['t'+tn]=fp
    # diagonal midpoints, touchpoint chord intersections
    V['Mac']=(A+C)/2;V['Mbd']=(B+D)/2
    if 'K' in V and 'Mc' in V:
        x1=lineX(V['K'],V['Mc'],V['L'],V['N'])
        if x1 is not None: V['KMcLN']=x1
        x2=lineX(V['K'],V['N'],V['L'],V['Mc'])
        if x2 is not None: V['KNcLM']=x2
    if any(not np.all(np.isfinite(v)) for k,v in V.items() if k!='rI'): return None
    if max(np.linalg.norm(v) for k,v in V.items() if k!='rI')>1e3: return None
    # store circle registry inside V as special key
    circs['OMG']=(np.array([0.0,0.0]),1.0)
    circs['INC']=(I,rI)
    V['_circs']=circs
    return V

def coll3(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 1.0
    return abs(np.cross(v1,v2))/n1/n2
def concyc4(P1,P2,P3,P4):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 1.0
    if abs(np.cross(v1,v2))/n1/n2 < 0.02: return 1.0
    cc,r=circle3(P1,P2,P3)
    if cc is None or r is None or r<1e-9 or r>200: return 1.0
    return abs(np.linalg.norm(P4-cc)-r)/max(r,1e-9)

def main(seed0=0,nq=50):
    rng=np.random.RandomState(seed0)
    quads=[]
    tries=0
    while len(quads)<nq and tries<40000:
        tries+=1
        V=build_bicen(rng)
        if V is not None: quads.append(V)
    print('built',len(quads),'bicentric quads in',tries,'tries',flush=True)
    names=sorted(set.intersection(*[set(k for k in q.keys() if not k.startswith('_') and k!='rI') for q in quads]))
    print('pool size:',len(names),flush=True)
    out=open('bicen_hits.log','a')
    tstart=time.time()
    q0=quads[0]
    # baseline triviality mask
    baselines=[]
    for xy in [('A','B'),('B','C'),('C','D'),('D','A'),('A','C'),('B','D')]:
        baselines.append((q0[xy[0]],q0[xy[1]]))
    def on_baseline_obj(tri):
        pts=[q0[t] for t in tri]
        for X,Y in baselines:
            if all(coll3(X,Y,p)<1e-7 for p in pts): return True
        return False
    # omega membership: A,B,C,D,mAB,.. all on unit circle trivially
    OMGSET={'A','B','C','D','mAB','mBC','mCD','mDA'}
    INCSET={'K','L','Mc','N'}
    # ---- collinear triple scan ----
    hits=[]
    for tri in combinations(names,3):
        if on_baseline_obj(tri): continue
        ok=True;mx=0.0
        for q in quads[:8]:
            try: d=coll3(q[tri[0]],q[tri[1]],q[tri[2]])
            except Exception: ok=False;break
            if d>1e-9: ok=False;break
            mx=max(mx,d)
        if not ok: continue
        for q in quads[8:]:
            d=coll3(q[tri[0]],q[tri[1]],q[tri[2]])
            mx=max(mx,d)
        if mx<1e-9:
            hits.append(('COLL',tri,mx))
    print('coll hits:',len(hits),flush=True)
    for h in sorted(hits,key=lambda x:x[2])[:200]:
        print('  %.1e'%h[2],h[1],flush=True);out.write(str(h)+'\n');out.flush()
    # ---- concyc quadruples: skip subsets of Omega/incircle trivially concyclic ----
    hits2=[]
    for quad in combinations(names,4):
        s=set(quad)
        if s<=OMGSET or s<=INCSET: continue
        ok=True;mx=0.0
        for q in quads[:8]:
            best=1.0
            try:
                for perm in ((0,1,2,3),(0,1,3,2),(0,2,3,1),(1,2,3,0)):
                    pts=[q[quad[perm[0]]],q[quad[perm[1]]],q[quad[perm[2]]],q[quad[perm[3]]]]
                    best=min(best,concyc4(*pts))
            except Exception: ok=False;break
            if best>1e-9: ok=False;break
            mx=max(mx,best)
        if not ok: continue
        for q in quads[8:]:
            best=1.0
            for perm in ((0,1,2,3),(0,1,3,2),(0,2,3,1),(1,2,3,0)):
                pts=[q[quad[perm[0]]],q[quad[perm[1]]],q[quad[perm[2]]],q[quad[perm[3]]]]
                best=min(best,concyc4(*pts))
            mx=max(mx,best)
        if mx<1e-9:
            hits2.append(('CONCYC',quad,mx))
    print('concyc hits:',len(hits2),'elapsed',time.time()-tstart,flush=True)
    for h in sorted(hits2,key=lambda x:x[2])[:200]:
        print('  %.1e'%h[2],h[1],flush=True);out.write(str(h)+'\n');out.flush()
    # ---- circle-circle tangency scan ----
    # collect common circle keys
    ckeys=sorted(set.intersection(*[set(q['_circs'].keys()) for q in quads]))
    thits=[]
    for c1,c2 in combinations(ckeys,2):
        mxI=0.0;mxE=0.0;oki=True;oke=True
        for q in quads[:12]:
            cc1,r1=q['_circs'][c1];cc2,r2=q['_circs'][c2]
            d=np.linalg.norm(cc1-cc2)
            if d<1e-9 or r1<1e-9 or r2<1e-9: oki=oke=False;break
            scale=max(r1,r2)
            dI=abs(d-abs(r1-r2))/scale;dE=abs(d-(r1+r2))/scale
            mxI=max(mxI,dI);mxE=max(mxE,dE)
            if dI>1e-9: oki=False
            if dE>1e-9: oke=False
            if not oki and not oke: break
        if oki and mxI<1e-9: thits.append(('TANG-INT',(c1,c2),mxI))
        if oke and mxE<1e-9: thits.append(('TANG-EXT',(c1,c2),mxE))
    print('tangency hits:',len(thits),flush=True)
    for h in thits:
        print('  ',h,flush=True);out.write(str(h)+'\n');out.flush()
    out.close()
    print('DONE',time.time()-tstart,flush=True)

if __name__=='__main__':
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 0
    nq=int(sys.argv[2]) if len(sys.argv)>2 else 50
    main(seed,nq)
