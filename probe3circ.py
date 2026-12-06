# three circles through ONE common point P (Miquel/Clifford territory, non-coaxal)
# probe: transversal grid second-intersection incidences
import numpy as np
from itertools import combinations
def lineX(p1,p2,p3,p4):
    d=(p2-p1);e=(p4-p3)
    M=np.array([[d[0],-e[0]],[d[1],-e[1]]])
    if abs(np.linalg.det(M))<1e-12: return None
    s=np.linalg.solve(M,p3-p1);return p1+s[0]*d
def cc3(p1,p2,p3):
    d=2*np.linalg.det(np.array([[p2[0]-p1[0],p3[0]-p1[0]],[p2[1]-p1[1],p3[1]-p1[1]]]))
    if abs(d)<1e-13: return None
    ux=((p1**2).sum()*(p2[1]-p3[1])+(p2**2).sum()*(p3[1]-p1[1])+(p3**2).sum()*(p1[1]-p2[1]))/d
    uy=((p1**2).sum()*(p3[0]-p2[0])+(p2**2).sum()*(p1[0]-p3[0])+(p3**2).sum()*(p2[0]-p1[0]))/d
    return np.array([ux,uy])
def second_isct(p1,p2,cen,r,through):
    dirv=p2-p1;w=through-cen
    return through+(-2*np.dot(w,dirv)/(dirv*dirv).sum())*dirv
def cc_isct(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd>r1+r2 or dd<abs(r1-r2): return None
    a=(dd*dd+r1*r1-r2*r2)/(2*dd);h=np.sqrt(max(r1*r1-a*a,0))
    m=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return m+h*perp,m-h*perp
def coldev(P,Q,R):
    d=Q-P;e=R-P
    return abs(d[0]*e[1]-d[1]*e[0])/max(np.linalg.norm(d)*np.linalg.norm(e),1e-12)
# config: circles (P,A,B),(P,B,C),(P,C,A) hmm — shares vertices too. Instead: 3 circles through P generic centers; lines through random pts cut all three.
res=[]
for seed in range(150):
    rg=np.random.RandomState(seed+31)
    P=np.array([0.0,0.0])
    cens=[];rs=[]
    ok=True
    for i in range(3):
        ang=rg.rand()*2*np.pi
        rr=rg.rand()*0.7+0.5
        cens.append(np.array([np.cos(ang),np.sin(ang)])*rr)  # P on circle: center at distance r from P
        rs.append(rr)
    # pairwise second intersections
    Q=[]
    for i,j in [(0,1),(0,2),(1,2)]:
        ii=cc_isct(cens[i],rs[i],cens[j],rs[j])
        if ii is None: ok=False;break
        p1,p2=ii
        Q.append(p2 if np.linalg.norm(p1-P)<np.linalg.norm(p2-P) else p1)
    if not ok: continue
    Q12,Q13,Q23=Q
    # random transversal line cutting all three circles: second intersections per circle
    t=rg.rand()*2*np.pi
    base=rg.randn(2)
    dirv=np.array([np.cos(t),np.sin(t)])
    def line_circle2nd(cen,r):
        # intersections: solve |base+s dir - cen|²=r²
        w=base-cen
        bb=2*np.dot(w,dirv);cc=np.dot(w,w)-r*r
        disc=bb*bb-4*cc
        if disc<0: return None
        s1=(-bb+np.sqrt(disc))/2;s2=(-bb-np.sqrt(disc))/2
        return base+s1*dirv,base+s2*dirv
    g=[line_circle2nd(cens[i],rs[i]) for i in range(3)]
    if any(x is None for x in g): continue
    # probe incidences: connectors between second-iscts across circles collinear with Q points?
    tests={}
    for (i1,a1),(i2,a2) in [((0,0),(1,0)),((0,0),(1,1)),((0,1),(1,0)),((0,1),(1,1))]:
        x=lineX(g[i1][a1],g[i1][1-a1] if False else g[i2][a2],Q12,Q13)
    # simpler battery: are connector lines between circle1-circle2 isct points concurrent/collinear with Q12?
    d={}
    for nm,pt in [('Q12',Q12),('Q13',Q13),('Q23',Q23)]:
        for i in range(3):
            for j in range(i+1,3):
                for a in range(2):
                    for b in range(2):
                        d[f'{nm}_conn{i}{j}{a}{b}']=coldev(g[i][a],g[j][b],pt)
    res.append(d)
# aggregate
keys=res[0].keys()
for k in sorted(keys):
    v=np.array([r[k] for r in res])
    if v.min()<1e-9: print('HIT?',k,'min',v.min(),'frac<1e-6',(v<1e-6).mean())
print('probe done, nconf',len(res))
