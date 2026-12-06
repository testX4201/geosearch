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

def web(X1,ua,ub,h,which_ab_assignment=True):
    # ell: y=0, m: y=h. circle through X1 tangent to m at (u,h): center (u, yc) on vertical x=u; radius = |h-yc|; passes X1
    # (x1-u)^2+(y1-yc)^2 = (h-yc)^2 → solve yc
    def mkcirc(u):
        x0,y0=X1
        # (x0-u)^2 + (y0-yc)^2 = (h-yc)^2 → (x0-u)^2 + y0^2 -2y0yc = h^2 -2h yc → yc(2h-2y0) = h^2 - y0^2 - (x0-u)^2
        den=2*(h-y0)
        if abs(den)<1e-9: return None
        yc=(h*h-y0*y0-(x0-u)**2)/den
        r=abs(h-yc)
        return np.array([u,yc]),r
    r1v=mkcirc(ua);r2v=mkcirc(ub)
    if not r1v or not r2v: return None
    ca,ra=r1v;cb,rb=r2v
    def intersect(c,r):
        dy=0-c[1]
        if r*r-dy*dy<1e-12: return None
        dx=np.sqrt(max(r*r-dy*dy,0))
        return np.array([c[0]-dx,0]),np.array([c[0]+dx,0])
    i1=intersect(ca,ra);i2=intersect(cb,rb)
    if not i1 or not i2: return None
    # assignment: in real web alpha=(X1,A',C') with A left of C — and D,C interleaved — copy real pattern: A,C from alpha sorted by x
    p1,p2=i1
    Ai,Ci=(p1,p2) if p1[0]<p2[0] else (p2,p1)
    q1,q2=i2
    # real: D left of B — D near C, B far — assign D=q-left? in real: B param 4.442 D 1.004 — yes D left B
    Di,Bi=(q1,q2) if q1[0]<q2[0] else (q2,q1)
    g1=ccen(X1,Ai,Bi);g2=ccen(X1,Ci,Di)
    if g1 is None or g2 is None: return None
    rg1=np.linalg.norm(g1-X1);rg2=np.linalg.norm(g2-X1)
    dvec=g2-g1;dd=np.linalg.norm(dvec)
    aa=(rg1*rg1-rg2*rg2+dd*dd)/(2*dd)
    h2=rg1*rg1-aa*aa
    if h2<0: return None
    mid=g1+dvec*aa/dd
    perp=np.array([-dvec[1],dvec[0]])/dd*np.sqrt(max(h2,0))
    cands=[mid+perp,mid-perp]
    Ei=cands[int(np.argmax([np.linalg.norm(c-X1) for c in cands]))]
    def gapcirc(g,rg,z0):
        def eqs(z):
            x,y,r=z
            c=np.array([x,y])
            return [np.linalg.norm(c-ca)-(ra-r),np.linalg.norm(c-cb)-(rb-r),np.linalg.norm(c-g)-(rg-r)]
        sol=fsolve(eqs,z0,full_output=True)
        z=sol[0]
        if max(abs(v) for v in eqs(z))>1e-7: return None
        if z[2]<=0: return None
        return np.array([z[0],z[1]]),z[2]
    z0=np.array([(ua+ub)/2,h/2,min(h/3,0.3)])
    gp1=gapcirc(g1,rg1,z0)
    gp2=gapcirc(g2,rg2,z0)
    if not gp1 or not gp2: return None
    cgp1,rgp1=gp1;cgp2,rgp2=gp2
    dd1=np.linalg.norm(cgp1-g1);T1i=g1+(cgp1-g1)*rg1/dd1
    dd2=np.linalg.norm(cgp2-g2);T2i=g2+(cgp2-g2)*rg2/dd2
    return Ei,T1i,T2i,(ca,ra,cb,rb,Ai,Bi,Ci,Di)

# real parameters
X1=np.array([0.742,-0.5]);h=0.889;ua0,ub0=0.669,2.723
print('control (real params):')
r=web(X1,ua0,ub0,h)
if r: print('  collv E T1 T2: %.3e'%collv(r[0],r[1],r[2]))
else: print('  build fail')
print('perturb ua:')
for du in [-0.3,-0.15,0.15,0.3]:
    r=web(X1,ua0+du,ub0,h)
    if r: print('  ua%+.2f: collv %.3e'%(du,collv(r[0],r[1],r[2])))
    else: print('  ua%+.2f: build fail'%du)
print('perturb ub:')
for du in [-0.3,0.3]:
    r=web(X1,ua0,ub0+du,h)
    if r: print('  ub%+.2f: collv %.3e'%(du,collv(r[0],r[1],r[2])))
    else: print('  ub%+.2f: build fail'%du)
print('perturb h:')
for dh in [-0.15,0.15]:
    r=web(X1,ua0,ub0,h+dh)
    if r: print('  h%+.2f: collv %.3e'%(dh,collv(r[0],r[1],r[2])))
    else: print('  h%+.2f: build fail'%dh)
