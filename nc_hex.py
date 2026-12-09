"""Non-cyclic backward-invention scan helpers."""
import numpy as np
from itertools import combinations

def lineX(P1,P2,P3,P4):
    d1=P2-P1; d2=P4-P3
    A=np.array([[d1[0],-d2[0]],[d1[1],-d2[1]]])
    if abs(np.linalg.det(A))<1e-12: return None
    t=np.linalg.solve(A,P3-P1)[0]
    return P1+t*d1

def coll3(a,b,c):
    return abs(np.cross(b-a,c-a))/max(np.linalg.norm(b-a)*np.linalg.norm(c-a),1e-9)

def concur(L1,L2,L3):
    X=lineX(*L1[:2],*L2[2:] if len(L2)>2 else L2[:2])
    X=lineX(L1[0],L1[1],L2[0],L2[1])
    if X is None: return 9.0
    return coll3(X,L3[0],L3[1])

def circle3(a,b,c):
    A=np.array([[2*(b[0]-a[0]),2*(b[1]-a[1])],[2*(c[0]-a[0]),2*(c[1]-a[1])]])
    if abs(np.linalg.det(A))<1e-11: return None,0
    rhs=np.array([b@b-a@a,c@c-a@a])
    try: cc=np.linalg.solve(A,rhs)
    except Exception: return None,0
    return cc,np.linalg.norm(cc-a)

def oncir(p,cc,r): return abs(np.linalg.norm(p-cc)-r)/max(r,1e-9)

def perp(v1,v2):
    return abs(v1@v2)/max(np.linalg.norm(v1)*np.linalg.norm(v2),1e-9)

def para(v1,v2):
    return abs(np.cross(v1,v2))/max(np.linalg.norm(v1)*np.linalg.norm(v2),1e-9)

def eqratio(a,b,c,d):
    return abs(np.linalg.norm(a-b)/max(np.linalg.norm(c-d),1e-9)-1)

def gen_hex3pp(rng):
    """hexagon with AB parallel DE, BC parallel EF, CD parallel FA. solve x,y for closure."""
    th=np.sort(rng.rand(3)*np.pi)
    if min(th[1]-th[0],th[2]-th[1])<0.25: return None
    e=[np.array([np.cos(t),np.sin(t)]) for t in th]
    u,v,w=0.4+rng.rand(3)*1.5
    z=0.4+rng.rand()*1.5
    s3=rng.choice([-1.0,1.0])
    rhs=-(u*e[0]+v*e[1]+w*e[2]+s3*z*e[2])
    try:
        sol=np.linalg.solve(np.stack([e[0],e[1]],axis=1),rhs)
    except Exception:
        return None
    x,y=sol
    if abs(x)<0.15 or abs(y)<0.15: return None
    A=np.array([0.,0.])
    B=A+u*e[0]; C=B+v*e[1]; D=C+w*e[2]; E=D+x*e[0]; F=E+y*e[1]
    P=np.array([A,B,C,D,E,F])
    if min(np.linalg.norm(P[i]-P[j]) for i in range(6) for j in range(i+1,6))<0.1: return None
    return P
