import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import mpmath as mp
mp.mp.dps=60
from bwcore import build5, randquads
# verify incidence (i): X on circle(E,Q,T1) at 60 digits using mpmath replay of fp64 pipeline inputs
# approach: compute in fp64 first to identify structure, then recompute key points in mp with same formulas
def mpv(x,y): return mp.matrix([mp.mpf(float(x)),mp.mpf(float(y))])
def mdot(P,Q): return P[0]*Q[0]+P[1]*Q[1]
def mp_lineX(P1,P2,P3,P4):
    x1,y1=P1[0],P1[1];x2,y2=P2[0],P2[1];x3,y3=P3[0],P3[1];x4,y4=P4[0],P4[1]
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return mp.matrix([px,py])
def mp_incenter(A,B,C):
    def norm(P): return mp.sqrt(P[0]**2+P[1]**2)
    a=norm(B-C);b=norm(A-C);c=norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def mp_foot(P,X,Y):
    v=Y-X
    return X+(mdot(P-X,v)/mdot(v,v))*v
def mp_ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    a2=mdot(A,A);b2=mdot(B,B);c2=mdot(C,C)
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return mp.matrix([ux,uy])
def mp_curvi(A,B,C,D):
    # tangent lines AC, BD; unit circle. wedge arc AB. replicate fp64 logic in mp
    P=mp_lineX(A,C,B,D)
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=mp.sqrt(a*a+b*b)
        return mp.matrix([a/n,b/n,c/n])
    l1=lnform(A,C);l2=lnform(B,D)
    out=[]
    for sgn in (1,-1):
        bis=l1-sgn*l2
        nrm=mp.sqrt(bis[0]**2+bis[1]**2)
        if nrm<mp.mpf('1e-30'): continue
        p0=mp.matrix([-bis[0]*bis[2]/(nrm*nrm),-bis[1]*bis[2]/(nrm*nrm)])
        d=mp.matrix([-bis[1]/nrm,bis[0]/nrm])
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        pd=mdot(p0,d);p2=mdot(p0,p0)
        for s2 in (1,-1):
            Aq=1-g1*g1
            Bq=2*pd+2*s2*g1-2*g0*g1
            Cq=p2-1+2*s2*g0-g0*g0
            disc=Bq*Bq-4*Aq*Cq
            if disc<0: continue
            sq=mp.sqrt(disc)
            rts=[(-Bq+sq)/(2*Aq),(-Bq-sq)/(2*Aq)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<mp.mpf('1e-20') or r>2: continue
                cn=mp.sqrt(mdot(c,c))
                if abs(cn-(1-r))>mp.mpf('1e-15'): continue
                tom=c/cn
                out.append((c,r,tom))
    if not out: return None
    abm=(A+B)/2
    abm=abm/mp.sqrt(mdot(abm,abm))
    def dist(p,q): return mp.sqrt(mdot(p-q,p-q))
    best=min(out,key=lambda s: dist(s[2],abm))
    return best
rng=np.random.RandomState(7)
nq=3
angslist=[]
while len(angslist)<nq:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.4 or max(gaps)>3.3: continue
    angslist.append(angs)
worst=mp.mpf('0')
for angs in angslist:
    # exact-in-mp points on unit circle from mp angles
    q=[]
    for a in angs:
        am=mp.mpf(float(a))
        q.append(mp.matrix([mp.cos(am),mp.sin(am)]))
    A,B,C,D=q
    P=mp_lineX(A,C,B,D)
    E=mp_lineX(A,B,C,D)
    d2=mdot(P,P)
    Q=P*(mp.mpf(1)/d2)
    iPAB=mp_incenter(P,A,B)
    T1=mp_foot(iPAB,A,B)
    cur=mp_curvi(A,B,C,D)
    if cur is None: print('curvi failed');continue
    X=cur[2]
    cc=mp_ccen(E,Q,T1)
    r=mp.sqrt(mdot(E-cc,E-cc))
    dev=abs(mp.sqrt(mdot(X-cc,X-cc))-r)
    worst=max(worst,dev)
    print('60-digit dev:',mp.nstr(dev,6))
print('worst:',mp.nstr(worst,6))
