# inversion engine: encode hard-template constructions parametrically, fp64 verify,
# then scan mutation neighborhoods for machine-floor truth.
import numpy as np, random, time
import warnings; warnings.filterwarnings('ignore')

def gen_cyc(n,seed):
    r=np.random.RandomState(seed);qs=[]
    while len(qs)<n:
        a,b,c=r.rand(3)*4.0+0.7
        dd=2*np.pi-a-b-c
        if dd<0.5: continue
        th=0;pts=[]
        for arc in [a,b,c,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            th+=arc
        qs.append(pts)
    return qs

def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-11: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])

def circumcenter(A,B,C):
    M=np.array([[2*(B[0]-A[0]),2*(B[1]-A[1])],[2*(C[0]-A[0]),2*(C[1]-A[1])]])
    rhs=np.array([B@B-A@A,C@C-A@A])
    return np.linalg.solve(M,rhs)

def circle_isect(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12 or dd>r1+r2 or dd<abs(r1-r2): return None
    a=(r1*r1-r2*r2+dd*dd)/(2*dd)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(max(h2,0))
    pm=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return pm+h*perp, pm-h*perp

def second_circ_isect(A,B,C,D2,E2):
    # second intersection of circumcircles of triangles ABC and D2E2F... simpler: build both circles, intersect, return the non-shared point
    pass

def foot(X,A,B):
    v=B-A;vv=np.dot(v,v)
    return A+np.dot(X-A,v)/vv*v

def coldev(A,B,C):
    v=B-A;n=np.linalg.norm(v)
    if n<1e-9: return 9
    return abs(np.cross(v,C-A))/n

def g20(pts, ratioN=0.5, projlines=('AB','CD'), midof='PM'):
    # g20: cyclic ABCD center O. P=ACxBD. M = second intersection of circumcircles AOC, BOD.
    # X,Y projections of M onto AB,CD. N midpoint of PM. prove X,Y,N collinear.
    A,B,C,D=pts
    O=np.zeros(2)
    P=lineX(A,C,B,D)
    if P is None: return None
    c1=circumcenter(A,O,C);c2=circumcenter(B,O,D)
    r1=np.linalg.norm(A-c1);r2=np.linalg.norm(B-c2)
    ii=circle_isect(c1,r1,c2,r2)
    if ii is None: return None
    # one intersection is O; pick other
    M=ii[0] if np.linalg.norm(ii[0]-O)>np.linalg.norm(ii[1]-O) else ii[1]
    lines={'AB':(A,B),'CD':(C,D),'AD':(A,D),'BC':(B,C),'AC':(A,C),'BD':(B,D)}
    l1,l2=projlines
    X=foot(M,*lines[l1]);Y=foot(M,*lines[l2])
    q={'P':P,'M':M,'O':O}
    base=q[midof[0]] if midof[0] in q else P
    other=q[midof[1]] if len(midof)>1 and midof[1] in q else M
    N=base+(other-base)*ratioN
    return X,Y,N,M,P

def test_g20():
    devs=[]
    for pts in gen_cyc(6,5):
        r=g20(pts)
        if r is None: continue
        X,Y,N,M,P=r
        devs.append(coldev(X,Y,N))
    return devs

if __name__=='__main__':
    print('g20 validation devs (should be machine floor):')
    print(['%.2e'%d for d in test_g20()])
