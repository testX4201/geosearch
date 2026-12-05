exec(open("inversion.py").read().split("if False")[0])
import numpy as np
def bisector_foot_on_AC(pts,vI):
    # bisector at vertex vI (B=1 or D=3) meets AC
    A,B,C,D=pts
    V=pts[vI]
    nb={'1':[0,2],'3':[2,0],'0':[1,3],'2':[1,3]}[str(vI)]
    P1,P2=pts[nb[0]],pts[nb[1]]
    u1=(P1-V)/np.linalg.norm(P1-V);u2=(P2-V)/np.linalg.norm(P2-V)
    bd=u1+u2
    return lineX(V,V+bd,pts[0],pts[2])
def circle_tangent_center(through, tangpt, tanline1, tanline2):
    # center: on perpendicular to AC at tangent point, equidistant to 'through' point
    d=tanline2-tanline1
    n=np.array([-d[1],d[0]])/np.linalg.norm(d)
    # center = tangpt + s*n; |c-tangpt|^2 = |c-through|^2
    # s^2 = |tangpt+s n - through|^2 => 0 = |tangpt-through|^2 + 2 s n·(tangpt-through)
    v=tangpt-through
    s=-np.dot(v,v)/(2*np.dot(n,v))
    return tangpt+s*n
def analyze_g5(pts,mode='orig',r1=None,r2=None):
    A,B,C,D=pts
    if mode=='orig':
        B1=bisector_foot_on_AC(pts,1)
        D1=bisector_foot_on_AC(pts,3)
    else:
        B1=A+(C-A)*r1
        D1=A+(C-A)*r2
    if B1 is None or D1 is None: return None
    # check condition BD1 parallel DB1
    d1=D1-B;d2=B1-D
    par=abs(np.cross(d1,d2))/np.linalg.norm(d1)/np.linalg.norm(d2)
    OB=circle_tangent_center(B,D1,A,C)
    OD=circle_tangent_center(D,B1,A,C)
    # O (origin) on line OBOD?
    dev=coldev(np.zeros(2),OB,OD)
    return par,dev,B1,D1,OB,OD
if __name__=='__main__':
    gq=gen_cyc(8,5)
    pars=[];devs=[]
    for pts in gq:
        r=analyze_g5(pts)
        if r is None: continue
        par,dev,B1,D1,OB,OD=r
        pars.append(par)
    print('parallelism devs in random quads (conditional — not zero normally):',['%.2f'%p for p in pars])
    # conditioned test: scan quads until finding ones with small par, check dev
    found=[]
    for seed in range(100,400):
        pts=gen_cyc(1,seed)[0]
        r=analyze_g5(pts)
        if r is None: continue
        if r[0]<0.01:
            found.append(r[1])
    print('O-on-line devs in conditioned quads (should be small if theorem):',['%.1e'%d for d in found[:8]],'n=',len(found))
