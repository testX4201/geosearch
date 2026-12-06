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

def web(X1,ua,ub,h):
    def mkcirc(u):
        x0,y0=X1
        den=2*(h-y0)
        if abs(den)<1e-9: return None
        yc=(h*h-y0*y0-(x0-u)**2)/den
        r=abs(h-yc)
        return np.array([u,yc]),r
    r1v=mkcirc(ua);r2v=mkcirc(ub)
    if not r1v or not r2v: return None,'circ'
    ca,ra=r1v;cb,rb=r2v
    def intersect(c,r):
        dy=-c[1]
        if r*r-dy*dy<1e-12: return None
        dx=np.sqrt(max(r*r-dy*dy,0))
        return np.array([c[0]-dx,0]),np.array([c[0]+dx,0])
    i1=intersect(ca,ra);i2=intersect(cb,rb)
    if not i1 or not i2: return None,'intersect'
    p1,p2=i1
    Ai,Ci=(p1,p2) if p1[0]<p2[0] else (p2,p1)
    q1,q2=i2
    Di,Bi=(q1,q2) if q1[0]<q2[0] else (q2,q1)
    g1=ccen(X1,Ai,Bi);g2=ccen(X1,Ci,Di)
    if g1 is None or g2 is None: return None,'gamma'
    rg1=np.linalg.norm(g1-X1);rg2=np.linalg.norm(g2-X1)
    dvec=g2-g1;ddl=np.linalg.norm(dvec)
    aa=(rg1*rg1-rg2*rg2+ddl*ddl)/(2*ddl)
    h2=rg1*rg1-aa*aa
    if h2<0: return None,'E'
    mid=g1+dvec*aa/ddl
    perp=np.array([-dvec[1],dvec[0]])/ddl*np.sqrt(max(h2,0))
    cands=[mid+perp,mid-perp]
    Ei=cands[int(np.argmax([np.linalg.norm(c-X1) for c in cands]))]
    # gap circle: EXTERNAL tangency to alpha,beta; INTERNAL inside gamma: dist(g,cgp)=rg-rgp
    def gapcirc(g,rg,z0):
        def eqs(z):
            x,y,r=z
            c=np.array([x,y])
            return [np.linalg.norm(c-ca)-(ra+r),np.linalg.norm(c-cb)-(rb+r),np.linalg.norm(c-g)-(rg-r)]
        sol=fsolve(eqs,z0,full_output=True)
        z=sol[0]
        if max(abs(v) for v in eqs(z))>1e-7 or z[2]<=0: return None
        return np.array([z[0],z[1]]),z[2]
    out={}
    # find good z0: gap1 inside gamma1 near tangency region — use midpoint between centers hmm — try few seeds
    gps=[]
    for z0 in [np.array([ua,h*0.4,0.2]),np.array([ub,h*0.4,0.2]),np.array([(ua+ub)/2,-0.3,0.3]),np.array([(ua+ub)/2,0.6*h,0.25]),np.array([X1[0],X1[1]+0.4,0.2])]:
        g1res=gapcirc(g1,rg1,z0)
        if g1res: break
    if not g1res: return None,'gap1'
    for z0 in [np.array([ua,h*0.4,0.2]),np.array([ub,h*0.4,0.2]),np.array([(ua+ub)/2,-0.3,0.3]),np.array([(ua+ub)/2,0.6*h,0.25]),np.array([X1[0],X1[1]+0.4,0.2])]:
        g2res=gapcirc(g2,rg2,z0)
        if g2res: break
    if not g2res: return None,'gap2'
    cgp1,rgp1=g1res;cgp2,rgp2=g2res
    dd1=np.linalg.norm(cgp1-g1);T1i=g1+(cgp1-g1)*rg1/dd1
    dd2=np.linalg.norm(cgp2-g2);T2i=g2+(cgp2-g2)*rg2/dd2
    return (Ei,T1i,T2i),'ok'

X1=np.array([0.742,-0.5]);h=0.889;ua0,ub0=0.669,2.723
r,st=web(X1,ua0,ub0,h)
print('control:',st, 'collv %.3e'%collv(r[0],r[1],r[2]) if r else '')
# compare against actual real-web values: E' norm coords earlier — can't directly, but collinearity is the test
for lbl,args in [('ua-0.15',(ua0-0.15,ub0,h)),('ua+0.15',(ua0+0.15,ub0,h)),('ub-0.3',(ua0,ub0-0.3,h)),('ub+0.3',(ua0,ub0+0.3,h)),('h-0.1',(ua0,ub0,h-0.1)),('h+0.1',(ua0,ub0,h+0.1))]:
    r,st=web(X1,args[0],args[1],args[2])
    print('%s:'%lbl,st,'collv %.3e'%collv(r[0],r[1],r[2]) if r else '')
