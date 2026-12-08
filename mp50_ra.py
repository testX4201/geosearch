"""mp50 verification of (Hp,I,Ma,Ra) and (H,Ha,I,Ra)."""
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
def exc(A,B,C,w):
    a=norm(sub(B,C));b=norm(sub(A,C));c=norm(sub(A,B))
    if w=='a': return V((-a*A[0]+b*B[0]+c*C[0])/(-a+b+c),(-a*A[1]+b*B[1]+c*C[1])/(-a+b+c))
    return None

def verify(angs):
    a1,a2,a3=angs
    A=V(mp.cos(a1),mp.sin(a1));B=V(mp.cos(a2),mp.sin(a2));C=V(mp.cos(a3),mp.sin(a3))
    H=V(A[0]+B[0]+C[0],A[1]+B[1]+C[1])
    I=incenter(A,B,C)
    Ia=exc(A,B,C,'a')
    Ma=V((B[0]+C[0])/2,(B[1]+C[1])/2)
    Ha=foot(H,B,C)
    Hp=foot(H,Ma,A)  # foot of H on median AMa
    Jb=foot(Ia,A,B);Jc=foot(Ia,A,C)
    Ra=refl(Ia,Jb,Jc)
    res={}
    c1,r1=circle3(Hp,I,Ma)
    res['HpIMaRa']=oncir(Ra,c1,r1)
    c2,r2=circle3(H,Ha,I)
    res['HHaIRa']=oncir(Ra,c2,r2)
    return res

for angs in [(mp.mpf('0.3'),mp.mpf('2.2'),mp.mpf('4.4')),(mp.mpf('0.9'),mp.mpf('2.9'),mp.mpf('5.1')),(mp.mpf('0.2'),mp.mpf('1.5'),mp.mpf('4.0'))]:
    r=verify(angs)
    print(mp.nstr(r['HpIMaRa'],4),mp.nstr(r['HHaIRa'],4))
