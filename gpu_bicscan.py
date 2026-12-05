import torch, pickle, time
dev='cuda'
torch.set_grad_enabled(False)
# Bicentric quad via porism: incircle unit at origin; circumcenter at (d,0), radius R with Fuss: 1/(R-d)^2+1/(R+d)^2 = 1/r^2 hmm — actually 1/(R+d)^2+1/(R-d)^2=1/r^2 for bicentric hmm — standard Fuss: 2r^2(R^2+d^2)=(R^2-d^2)^2 hmm use numeric solve
import numpy as np
def fuss_R(d,r):
    # solve 1/(R+d)^2+1/(R-d)^2=1/r^2 for R>d hmm — bisect
    lo,hi=d+1e-6,d+10*r+10
    def f(R):return 1/(R+d)**2+1/(R-d)**2-1/r**2
    for _ in range(200):
        mid=(lo+hi)/2
        if f(mid)>0:lo=mid
        else:hi=mid
    return (lo+hi)/2
def bicentric_vertices(d,r,phi0):
    # porism: start at angle phi0 on circumcircle, iteratively tangent-chord
    R=fuss_R(d,r)
    cx=np.array([d,0.0])
    verts=[]
    P=cx+R*np.array([np.cos(phi0),np.sin(phi0)])
    for i in range(4):
        verts.append(P)
        # chord through P tangent to unit circle: foot of tangent — tangent lines from P to unit circle; take the one continuing the chain hmm — tangent point T: perpendicular foot. Two tangents: choose consistently (e.g. ccw)
        # line through P tangent to unit circle: distance from origin = 1 hmm — parametrize direction by angle; solve
        # tangent points from P: angle
        L=np.linalg.norm(P)
        if L<=1+1e-9:return None
        base=np.arctan2(P[1],P[0])
        alpha=np.arccos(1/L)
        # two tangent directions — pick the one rotating consistently ccw: use tangent at base+alpha hmm — need consistent orientation
        tang_ang=base+alpha
        T=np.array([np.cos(tang_ang),np.sin(tang_ang)])
        # line P-T extended meets circumcircle again at Q
        dirv=T-P;dirv=dirv/np.linalg.norm(dirv)
        # intersect line with circle center cx radius R: solve |P+t dir - cx|^2=R^2
        oc=P-cx
        b=2*np.dot(oc,dirv);c=np.dot(oc,oc)-R*R
        disc=b*b-4*c
        if disc<0:return None
        sq=np.sqrt(disc)
        # two roots t — one is ~0 hmm — P on circle so t=0 hmm — take the other root
        t1=(-b+sq)/2;t2=(-b-sq)/2
        t=t1 if abs(t1)>1e-9 else t2
        if abs(t)<1e-9:t=t2 if abs(t2)>1e-9 else t1
        P=P+t*dirv
    # check closure
    if np.linalg.norm(P-verts[0])>0.05:return None
    return verts[:4]
# test generation
ok=0
for trial in range(20):
    d=np.random.rand()*0.3+0.1
    r=1.0
    phi=np.random.rand()*6.28
    v=bicentric_vertices(d,r,phi)
    if v is not None:ok+=1
print('porism success',ok,'/20',flush=True)
if ok>10:
    print('GENERATOR WORKS — scan implementation next heartbeat',flush=True)
