"""mp60 verification of flagship bicentric survivors. Reimplements construction in mpmath mp60."""
import mpmath as mp
mp.mp.dps=60

def pt(x): return mp.matrix([mp.cos(x),mp.sin(x)])
def lineX(P1,P2,P3,P4):
    v1=P2-P1;v2=P4-P3
    A=mp.matrix([[v1[0],-v2[0]],[v1[1],-v2[1]]])
    b=P3-P1
    det=A[0,0]*A[1,1]-A[0,1]*A[1,0]
    if abs(det)<mp.mpf('1e-40'): return None
    t=(b[0]*A[1,1]-b[1]*A[1,0])/det  # hmm careful: solve properly
    # solve A [t,s]^T = b
    det=A[0,0]*A[1,1]-A[0,1]*A[1,0]
    t=(b[0]*A[1,1]-A[0,1]*b[1])/det
    s=(A[0,0]*b[1]-b[0]*A[1,0])/det
    return P1+t*v1

def dotp(u,v): return u[0]*v[0]+u[1]*v[1]
def norm(v): return mp.sqrt(v[0]**2+v[1]**2)
def dist(A,B): return norm(A-B)

def incenter(A,B,C):
    a=dist(B,C);b=dist(A,C);c=dist(A,B)
    return (a*A+b*B+c*C)/(a+b+c)

def foot(P,X,Y):
    v=Y-X
    t=dotp(P-X,v)/dotp(v,v)
    return X+t*v

def circle3(A,B,C):
    ax,ay=A[0],A[1];bx,by=B[0],B[1];cx,cy=C[0],C[1]
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<mp.mpf('1e-40'): return None
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    c=mp.matrix([ux,uy]);return c,norm(c-A)

def solveD(al,be,ga):
    a=be-al;b=ga-be
    f=lambda x: mp.sin(a/2)+mp.sin((x-ga)/2)-mp.sin(b/2)-mp.sin((al+2*mp.pi-x)/2)
    lo=ga+mp.mpf('1e-20');hi=al+2*mp.pi-mp.mpf('1e-20')
    flo=f(lo);fhi=f(hi)
    if flo*fhi>0: return None
    for _ in range(200):
        mid=(lo+hi)/2
        fm=f(mid)
        if flo*fm<=0: hi=mid;fhi=fm
        else: lo=mid;flo=fm
    return (lo+hi)/2

def build_bicen_mp(al,be,ga):
    de=solveD(al,be,ga)
    if de is None: return None
    A,B,C,D=pt(al),pt(be),pt(ga),pt(de)
    return A,B,C,D

def curvi_incircle_mp(A,B,C,D,quad_pts):
    P=lineX(quad_pts[0],quad_pts[2],quad_pts[1],quad_pts[3])
    if P is None: return None
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=mp.sqrt(a*a+b*b)
        return mp.matrix([a/n,b/n,c/n])
    Aq,Bq,Cq,Dq=quad_pts
    l1=lnform(Aq,Cq);l2=lnform(Bq,Dq)
    out=[]
    for sgn in (1,-1):
        bis=(l1-sgn*l2)
        nrm=mp.sqrt(bis[0]**2+bis[1]**2)
        if nrm<mp.mpf('1e-30'): continue
        p0=mp.matrix([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=mp.matrix([-bis[1],bis[0]])/nrm
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        pd=dotp(p0,d);p2=dotp(p0,p0)
        for s2 in (1,-1):
            qa=1-g1*g1
            qb=2*pd+2*s2*g1-2*g0*g1
            qc2=p2-1+2*s2*g0-g0*g0
            if abs(qa)<mp.mpf('1e-30'):
                if abs(qb)<mp.mpf('1e-30'): continue
                rts=[-qc2/qb]
            else:
                disc=qb*qb-4*qa*qc2
                if disc<0: continue
                sq=mp.sqrt(disc)
                rts=[(-qb+sq)/(2*qa),(-qb-sq)/(2*qa)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<mp.mpf('1e-20') or r>2: continue
                if abs(norm(c)-(1-r))>mp.mpf('1e-20'): continue
                cn=norm(c)
                tom=c/cn if cn>mp.mpf('1e-30') else None
                out.append({'center':c,'r':r,'tAC':foot(c,Aq,Cq),'tBD':foot(c,Bq,Dq),'tOm':tom})
    if not out: return None
    abmid=(A+B)/2
    n=norm(abmid)
    abmid=abmid/n
    best=min(out,key=lambda s: norm(s['tOm']-abmid) if s['tOm'] is not None else 99)
    return best

def build_pool_mp(A,B,C,D):
    p={'A':A,'B':B,'C':C,'D':D,'O':mp.matrix([0,0])}
    P=lineX(A,C,B,D);p['P']=P
    E=lineX(A,B,C,D);F=lineX(B,C,D,A)
    if E is not None: p['E']=E
    if F is not None: p['F']=F
    # incenter of quad: bisector intersection — use angle bisectors at A and B
    # tangent lengths: for tangential quad incenter = intersection of angle bisectors; compute via homothety of touchpoint offsets: simpler - use incircle center as intersection of lines parallel to sides at distance rI. Instead: solve directly: I equidistant from all 4 sides.
    # use numeric: since pitot holds, I = intersection of bisector at A and bisector at C
    def bisector_dir(X,Y,Z):
        # at vertex Y in angle XYZ
        v1=(X-Y)/norm(X-Y);v2=(Z-Y)/norm(Z-Y)
        return v1+v2
    dA=bisector_dir(D,A,B)
    dC=bisector_dir(B,C,D)
    I=lineX(A,A+dA,C,C+dC)
    p['I']=I
    # touchpoints: contact K on AB etc
    for nm,X,Y in (('K',A,B),('L',B,C),('Mc',C,D),('N',D,A)):
        p[nm]=foot(I,X,Y)
    # subtriangle incenters + touchpoints on the side opposite P or vertex
    for nm,X,Y,Z in (('PAB',P,A,B),('PBC',P,B,C),('PCD',P,C,D),('PDA',P,D,A),
                     ('ABC',A,B,C),('BCD',B,C,D),('CDA',C,D,A),('DAB',D,A,B)):
        p['i'+nm]=incenter(X,Y,Z)
    # t-points: touchpoint of incircle on the quad side: for PAB touchpoint on AB; for ABC touchpoint on BC? hmm original used specific defs; use foot to the side named by last two letters
    p['tPAB']=foot(p['iPAB'],A,B)
    p['tPBC']=foot(p['iPBC'],B,C)
    p['tPCD']=foot(p['iPCD'],C,D)
    p['tPDA']=foot(p['iPDA'],D,A)
    p['tBCD']=foot(p['iBCD'],C,D)
    p['tCDA']=foot(p['iCDA'],D,A)
    # curvi
    for wedge,(X,Y) in {'AB':(A,B),'BC':(B,C),'CD':(C,D),'DA':(D,A)}.items():
        s=curvi_incircle_mp(X,Y,C,D,[A,B,C,D])
        if s:
            p['c'+wedge]=s['center']
            p['om'+wedge]=s['tOm']
            p['l1'+wedge]=s['tAC']
            p['l2'+wedge]=s['tBD']
    return p

def concyc4_res(p,qt):
    pts=[p[k] for k in qt]
    cc=circle3(pts[0],pts[1],pts[2])
    if cc is None: return None
    c,r=cc
    return max(abs(norm(pts[3]-c)-r)/r, 0) , r

def test_hit(angles,qt):
    A,B,C,D=build_bicen_mp(*angles)
    p=build_pool_mp(A,B,C,D)
    if any(k not in p for k in qt): return None,'missing'
    r,radius=concyc4_res(p,qt)
    # check 4th on circle; also need first-3 circle then compare each
    return r,radius

HITS=[
 ('iPCD','iPDA','omCD','omDA'),
 ('l1CD','l1DA','omCD','omDA'),
 ('iBCD','iDAB','omCD','omDA'),
 ('iPAB','iPBC','omCD','omDA'),
 ('E','omCD','tPAB','tPCD'),
 ('Q','omCD','tPAB','tPCD'),
 ('I','N','iPBC','omDA'),
]
if __name__=='__main__':
    import sys
    tests=[(mp.mpf('0.3'),mp.mpf('1.5'),mp.mpf('3.1')),(mp.mpf('0.9'),mp.mpf('2.2'),mp.mpf('4.0'))]
    for ang in tests:
        de=solveD(*ang)
        print('delta exists:',de is not None)
        if de is None: continue
        for qt in HITS[:5]:
            A,B,C,D=build_bicen_mp(*ang)
            p=build_pool_mp(A,B,C,D)
            if any(k not in p for k in qt): print(qt,'missing');continue
            r,rad=concyc4_res(p,qt)
            print(qt,'mp60 residual:','%.3e'%mp.mpf(r))
        print('---')
