import numpy as np
from scipy.optimize import fsolve

def ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return np.array([ux,uy])
def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-12: return 9
    return abs(np.cross(v1,v2))/nv

def build_web(X1,ua,ub,te):
    # m: y=1. circles through X1=(x0,y0) tangent to y=1 at (u,1): center (u, 1-r), radius r, constraint (x0-u)^2+(y0-1+r)^2=r^2
    def mkcirc(u):
        x0,y0=X1
        # solve (x0-u)^2+(y0-1+r)^2 = r^2 → (x0-u)^2+(y0-1)^2+2(y0-1)r = 0
        # r = -((x0-u)^2+(y0-1)^2)/(2(y0-1))   [y0 != 1]
        r=-((x0-u)**2+(y0-1)**2)/(2*(y0-1))
        if r<=0: return None
        return np.array([u,1-r]),r
    r1v=mkcirc(ua);r2v=mkcirc(ub)
    if not r1v or not r2v: return None
    ca,ra=r1v;cb,rb=r2v
    def intersect(c,r,t):
        dy=t-c[1]
        if r*r-dy*dy<1e-12: return None
        dx=np.sqrt(r*r-dy*dy)
        return np.array([c[0]-dx,t]),np.array([c[0]+dx,t])
    i1=intersect(ca,ra,te);i2=intersect(cb,rb,te)
    if not i1 or not i2: return None
    Ai,Ci=i1;Bi,Di=i2
    g1=ccen(X1,Ai,Bi);g2=ccen(X1,Ci,Di)
    if g1 is None or g2 is None: return None
    rg1=np.linalg.norm(g1-X1);rg2=np.linalg.norm(g2-X1)
    # E' second intersection of circles g1,g2
    dvec=g2-g1;dd=np.linalg.norm(dvec)
    aa=(rg1*rg1-rg2*rg2+dd*dd)/(2*dd)
    h2=rg1*rg1-aa*aa
    if h2<0: return None
    mid=g1+dvec*aa/dd
    perp=np.array([-dvec[1],dvec[0]])/dd*np.sqrt(max(h2,0))
    cands=[mid+perp,mid-perp]
    Ei=max(cands,key=lambda p: np.linalg.norm(p-X1)) if min(np.linalg.norm(c-X1) for c in cands)<1e-9 else None
    if Ei is None:
        Ei=cands[np.argmin([np.linalg.norm(c-X1) for c in cands])]
        Ei=cands[np.argmax([np.linalg.norm(c-X1) for c in cands])]
    # gap circle: internal to alpha,beta; INTERNAL tangency with gamma (inside gamma): dist = rg - r
    def gapcirc(g,rg,z0):
        def eqs(z):
            x,y,r=z
            c=np.array([x,y])
            return [np.linalg.norm(c-ca)-(ra-r),np.linalg.norm(c-cb)-(rb-r),np.linalg.norm(c-g)-(rg-r)]
        sol=fsolve(eqs,z0,full_output=True)
        z=sol[0]
        if max(abs(v) for v in eqs(z))>1e-7: return None
        return np.array([z[0],z[1]]),z[2]
    z0=np.array([(ua+ub)/2,(1+te)/2,0.15])
    gp1=gapcirc(g1,rg1,z0)
    gp2=gapcirc(g2,rg2,z0)
    if not gp1 or not gp2: return None
    cgp1,rgp1=gp1;cgp2,rgp2=gp2
    dd1=np.linalg.norm(cgp1-g1);T1i=g1+(cgp1-g1)*rg1/dd1
    dd2=np.linalg.norm(cgp2-g2);T2i=g2+(cgp2-g2)*rg2/dd2
    return Ei,T1i,T2i

# test 1: reconstruct a REAL web — extract params from real inverted quad
import sys
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
from bwcore import build5, randquads
rng=np.random.RandomState(7)
q=randquads(rng,1)[0]
A,B,C,D=q
V=build5(*q)
X1r=V['cvABtOm']
Er,T1r,T2r=V['E'],V['tPAB_P'],V['tPCD_P']
def inv(pt):
    v=pt-X1r
    return X1r+v/np.dot(v,v)
Ai,Bi,Ci,Di,Eri,T1ri,T2ri=inv(A),inv(B),inv(C),inv(D),inv(Er),inv(T1r),inv(T2r)
# transform: rotate/translate so m horizontal y=1 — measure real geometry instead: just verify collinearity baseline
print('real web baseline collv E T1 T2: %.3e'%collv(Eri,T1ri,T2ri))
# now normalize coordinates: ell through Ai,Bi — rotate frame so ell horizontal
ddv=Bi-Ai;ddv=ddv/np.linalg.norm(ddv)
theta=-np.arctan2(ddv[1],ddv[0])
R=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
def norm(p): return R@(p-Ai)
pts={k:norm(p) for k,p in [('A',Ai),('B',Bi),('C',Ci),('D',Di),('E',Eri),('T1',T1ri),('T2',T2ri),('X1',X1r)]}
print('normalized: X1',np.round(pts['X1'],3),'A',np.round(pts['A'],3),'B',np.round(pts['B'],3),'C',np.round(pts['C'],3),'D',np.round(pts['D'],3))
# extract ua,ub params: tangency points of alpha,beta with m — m is parallel ell — find m height: arc midpoint positions — compute circle alpha center/radius in norm frame
an=ccen(pts['X1'],pts['A'],pts['C'])
bn=ccen(pts['X1'],pts['B'],pts['D'])
ra=np.linalg.norm(an-pts['X1']);rb=np.linalg.norm(bn-pts['X1'])
print('alpha center',np.round(an,3),'r',round(ra,3),'beta center',np.round(bn,3),'r',round(rb,3))
# m height: center y + r for tangent line parallel ell above
print('m height alpha side:',round(an[1]+ra,3),'beta side:',round(bn[1]+rb,3))
