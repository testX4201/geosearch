# alternative lane: general convex quad ABCD, E,F,P,Q Miquel, incenters I1..I4 of EBC,EAD,FAB,FCD
import numpy as np
from tangential_scan import lineX, circle3

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)

def build_alt(pts):
    A,B,C,D=pts
    E=lineX(A,B,C,D);F=lineX(B,C,D,A);P=lineX(A,C,B,D)
    if E is None or F is None or P is None: return None
    c1,r1=circle3(E,A,D)
    c2,r2=circle3(E,B,C)
    if c1 is None or c2 is None: return None
    d=c2-c1;dist=np.linalg.norm(d)
    if dist<1e-12: return None
    a=(r1*r1-r2*r2+dist*dist)/(2*dist)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(h2)
    pm=c1+a*d/dist
    perp=np.array([-d[1],d[0]])/dist
    cands=[pm+h*perp,pm-h*perp]
    Q=cands[0] if np.linalg.norm(cands[0]-E)>np.linalg.norm(cands[1]-E) else cands[1]
    I1=incenter(E,B,C);I2=incenter(E,A,D);I3=incenter(F,A,B);I4=incenter(F,C,D)
    return dict(A=A,B=B,C=C,D=D,E=E,F=F,P=P,Q=Q,I1=I1,I2=I2,I3=I3,I4=I4)

if __name__=='__main__':
    rng=np.random.RandomState(0)
    n=0
    while n<3:
        pts=rng.rand(4,2)*4
        # convexity check
        def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        cs=[cross(pts[i],pts[(i+1)%4],pts[(i+2)%4]) for i in range(4)]
        if not(all(x>0 for x in cs) or all(x<0 for x in cs)): continue
        r=build_alt(pts)
        if r is None: continue
        if any(np.linalg.norm(r[k])>1e3 for k in 'EFPQ'): continue
        n+=1
        print('built ok, Q=',r['Q'])
