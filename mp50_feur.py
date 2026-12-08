"""mp50 verification: extouch circumcircle passes through Fe."""
import mpmath as mp
mp.mp.dps=50
def V(x,y): return mp.matrix([x,y])
def norm(v): return mp.sqrt(v[0]**2+v[1]**2)
def sub(u,v): return V(u[0]-v[0],u[1]-v[1])
def add(u,v): return V(u[0]+v[0],u[1]+v[1])
def scal(t,u): return V(t*u[0],t*u[1])
def crossz(u,v): return u[0]*v[1]-u[1]*v[0]
def foot(P,X,Y):
    v=sub(Y,X)
    t=((P[0]-X[0])*v[0]+(P[1]-X[1])*v[1])/(v[0]**2+v[1]**2)
    return V(X[0]+t*v[0],X[1]+t*v[1])
def circle3(A,B,C):
    ax,ay=A[0],A[1];bx,by=B[0],B[1];cx,cy=C[0],C[1]
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    a2=ax*ax+ay*ay;b2=bx*bx+by*by;c2=cx*cx+cy*cy
    ux=(a2*(by-cy)+b2*(cy-ay)+c2*(ay-by))/d
    uy=(a2*(cx-bx)+b2*(ax-cx)+c2*(bx-ax))/d
    c=V(ux,uy)
    return c,norm(sub(c,A))
def oncir(P,c,r):
    return abs(norm(sub(P,c))-r)
def incenter(A,B,C):
    a=norm(sub(C,B));b=norm(sub(A,C));c=norm(sub(B,A))
    return V((a*A[0]+b*B[0]+c*C[0])/(a+b+c),(a*A[1]+b*B[1]+c*C[1])/(a+b+c))
def exc(A,B,C,w):
    a=norm(sub(B,C));b=norm(sub(A,C));c=norm(sub(A,B))
    if w=='a': return V((-a*A[0]+b*B[0]+c*C[0])/(-a+b+c),(-a*A[1]+b*B[1]+c*C[1])/(-a+b+c))
    if w=='b': return V((a*A[0]-b*B[0]+c*C[0])/(a-b+c),(a*A[1]-b*B[1]+c*C[1])/(a-b+c))
    return V((a*A[0]+b*B[0]-c*C[0])/(a+b-c),(a*A[1]+b*B[1]-c*C[1])/(a+b-c))

def verify(angs):
    a1,a2,a3=angs
    A=V(mp.cos(a1),mp.sin(a1));B=V(mp.cos(a2),mp.sin(a2));C=V(mp.cos(a3),mp.sin(a3))
    H=V(A[0]+B[0]+C[0],A[1]+B[1]+C[1])  # orthocenter, O at origin
    N=V(H[0]/2,H[1]/2)
    Ha=foot(H,B,C)
    r9=norm(sub(N,Ha))
    I=incenter(A,B,C)
    v=sub(I,N)
    d=norm(v)
    Fe=add(N,scal(r9/d,v))
    Ia=exc(A,B,C,'a');Ib=exc(A,B,C,'b');Ic=exc(A,B,C,'c')
    Ja=foot(Ia,B,C)
    Ub=foot(Ib,A,C)
    Uc=foot(Ic,A,B)
    c0,r0=circle3(Ja,Ub,Uc)
    return oncir(Fe,c0,r0)

for angs in [(mp.mpf('0.3'),mp.mpf('2.2'),mp.mpf('4.4')),(mp.mpf('0.9'),mp.mpf('2.9'),mp.mpf('5.1')),(mp.mpf('0.1'),mp.mpf('1.3'),mp.mpf('3.9'))]:
    print(mp.nstr(verify(angs),5))
