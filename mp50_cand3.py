"""mp50 verification of (Fa,Ja,Ra,W2)."""
import mpmath as mp
mp.mp.dps=50
def V(x,y): return mp.matrix([x,y])
def norm(v): return mp.sqrt(v[0]**2+v[1]**2)
def sub(u,v): return V(u[0]-v[0],u[1]-v[1])
def add(u,v): return V(u[0]+v[0],u[1]+v[1])
def scal(t,u): return V(t*u[0],t*u[1])
def foot(P,X,Y):
    v=sub(Y,X)
    t=((P[0]-X[0])*v[0]+(P[1]-X[1])*v[1])/(v[0]**2+v[1]**2)
    return V(X[0]+t*v[0],X[1]+t*v[1])
def refl(P,X,Y):
    f=foot(P,X,Y)
    return V(2*f[0]-P[0],2*f[1]-P[1])
def lineX(P1,P2,P3,P4):
    x1,y1=P1[0],P1[1];x2,y2=P2[0],P2[1];x3,y3=P3[0],P3[1];x4,y4=P4[0],P4[1]
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<mp.mpf('1e-40'): return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den
    return V(px,py)
def circle3(A,B,C):
    ax,ay=A[0],A[1];bx,by=B[0],B[1];cx,cy=C[0],C[1]
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    a2=ax*ax+ay*ay;b2=bx*bx+by*by;c2=cx*cx+cy*cy
    ux=(a2*(by-cy)+b2*(cy-ay)+c2*(ay-by))/d
    uy=(a2*(cx-bx)+b2*(ax-cx)+c2*(bx-ax))/d
    c=V(ux,uy)
    return c,norm(sub(c,A))
def oncir(P,c,r): return abs(norm(sub(P,c))-r)
def incenter(A,B,C):
    a=norm(sub(C,B));b=norm(sub(A,C));c=norm(sub(B,A))
    return V((a*A[0]+b*B[0]+c*C[0])/(a+b+c),(a*A[1]+b*B[1]+c*C[1])/(a+b+c))
def exc(A,B,C):
    a=norm(sub(B,C));b=norm(sub(A,C));c=norm(sub(A,B))
    return V((-a*A[0]+b*B[0]+c*C[0])/(-a+b+c),(-a*A[1]+b*B[1]+c*C[1])/(-a+b+c))

def verify(angs):
    a1,a2,a3=angs
    A=V(mp.cos(a1),mp.sin(a1));B=V(mp.cos(a2),mp.sin(a2));C=V(mp.cos(a3),mp.sin(a3))
    H=V(A[0]+B[0]+C[0],A[1]+B[1]+C[1])
    N=V(H[0]/2,H[1]/2)
    Ha=foot(H,B,C)
    r9=norm(sub(N,Ha))
    I=incenter(A,B,C)
    Ia=exc(A,B,C)
    # Fa on line N->Ia at r9
    v=sub(Ia,N)
    d=norm(v)
    Fa=add(N,scal(r9/d,v))
    Ja=foot(Ia,B,C)
    Jb=foot(Ia,A,B);Jc=foot(Ia,A,C)
    Ra=refl(Ia,Jb,Jc)
    W2=lineX(Ra,I,B,C)
    c0,r0=circle3(Fa,Ja,Ra)
    return oncir(W2,c0,r0)

for angs in [(mp.mpf('0.3'),mp.mpf('2.2'),mp.mpf('4.4')),(mp.mpf('0.9'),mp.mpf('2.9'),mp.mpf('5.1')),(mp.mpf('0.2'),mp.mpf('1.5'),mp.mpf('4.0')),(mp.mpf('1.1'),mp.mpf('3.3'),mp.mpf('4.9'))]:
    print(mp.nstr(verify(angs),4))
