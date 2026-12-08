"""mp60 verification of w9-host atoms."""
import mpmath as mp
mp.mp.dps=60
def V(x,y): return mp.matrix([x,y])
def norm(v): return mp.sqrt(v[0]**2+v[1]**2)
def circle3(A,B,C):
    ax,ay=A[0],A[1];bx,by=B[0],B[1];cx,cy=C[0],C[1]
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<mp.mpf('1e-40'): return None,None
    a2=ax*ax+ay*ay;b2=bx*bx+by*by;c2=cx*cx+cy*cy
    ux=(a2*(by-cy)+b2*(cy-ay)+c2*(ay-by))/d
    uy=(a2*(cx-bx)+b2*(ax-cx)+c2*(bx-ax))/d
    c=V(ux,uy)
    return c,norm(c-A)
def ortho(A,B,C):
    # orthocenter with circumcenter at origin: H=A+B+C
    return A+B+C
def line_circle2(P,Q,cc,r):
    v=Q-P
    aa=v[0]**2+v[1]**2
    w=P-cc
    bb=2*(w[0]*v[0]+w[1]*v[1])
    cq=w[0]**2+w[1]**2-r*r
    disc=bb*bb-4*aa*cq
    if disc<0: return None
    sq=mp.sqrt(disc)
    rts=[(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]
    rts.sort(key=lambda t:abs(t),reverse=True)
    t=rts[0]
    return V(P[0]+t*v[0],P[1]+t*v[1])
def circ_circ2(c1,r1,c2,r2,through):
    d=V(c2[0]-c1[0],c2[1]-c1[1])
    dd=d[0]**2+d[1]**2
    a=(dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a*dd
    if h2<0: return None
    base=V(c1[0]+a*d[0],c1[1]+a*d[1])
    h=mp.sqrt(max(h2,mp.mpf('0')))
    dn=mp.sqrt(dd)
    perp=V(-d[1]/dn,d[0]/dn)
    cands=[V(base[0]+h*perp[0],base[1]+h*perp[1]),V(base[0]-h*perp[0],base[1]-h*perp[1])]
    cands.sort(key=lambda z:norm(z-through),reverse=True)
    return cands[0]
def lineX(P1,P2,P3,P4):
    x1,y1=P1[0],P1[1];x2,y2=P2[0],P2[1];x3,y3=P3[0],P3[1];x4,y4=P4[0],P4[1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<mp.mpf('1e-40'): return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den
    return V(px,py)
def foot(P,X,Y):
    v=Y-X
    t=((P[0]-X[0])*v[0]+(P[1]-X[1])*v[1])/(v[0]**2+v[1]**2)
    return V(X[0]+t*v[0],X[1]+t*v[1])
def coll3(P,Q,R):
    return abs((Q[0]-P[0])*(R[1]-P[1])-(Q[1]-P[1])*(R[0]-P[0]))
def perpres(P,Q,R):
    v1=V(P[0]-Q[0],P[1]-Q[1]);v2=V(R[0]-Q[0],R[1]-Q[1])
    return abs(v1[0]*v2[0]+v1[1]*v2[1])/(norm(v1)*norm(v2))

def verify(seed_angles):
    a1,a2,a3=seed_angles
    A=V(mp.cos(a1),mp.sin(a1));B=V(mp.cos(a2),mp.sin(a2));C=V(mp.cos(a3),mp.sin(a3))
    H=A+B+C  # circumcenter at origin
    # ninepoint circle center N=H/2 radius: dist to foot of altitude
    N=V(H[0]/2,H[1]/2)
    fa=foot(H,B,C)
    r9=norm(N-fa)
    E=line_circle2(B,H,N,r9)
    F=line_circle2(C,H,N,r9)
    if E is None or F is None: return None
    # (AEF) circle
    cAEF,rAEF=circle3(A,E,F)
    if cAEF is None: return None
    X=line_circle2(A,H,cAEF,rAEF)
    if X is None: return None
    cXBC,rXBC=circle3(X,B,C)
    cXEF,rXEF=circle3(X,E,F)
    if cXBC is None or cXEF is None: return None
    M1=circ_circ2(cXBC,rXBC,cXEF,rXEF,X)
    if M1 is None: return None
    Z=lineX(B,F,C,E)
    out={}
    out['coll_HM1X']=coll3(H,M1,X)
    out['perp_AM1H']=perpres(A,M1,H)
    if Z is not None: out['coll_AXZ']=coll3(A,X,Z)
    return out

import sys
res=verify((mp.mpf('0.3'),mp.mpf('2.2'),mp.mpf('4.4')))
if res:
    for k,v in res.items(): print(k, mp.nstr(v,6))
res2=verify((mp.mpf('0.9'),mp.mpf('2.9'),mp.mpf('5.1')))
if res2:
    for k,v in res2.items(): print('w2',k, mp.nstr(v,6))
