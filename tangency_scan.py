import numpy as np, itertools
from japan_scan import rand_cyclic, incenter
from tangential_scan import lineX, circle3
def incircle(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    I=(a*A+b*B+c*C)/(a+b+c)
    r=abs(np.cross(B-A,C-A))/(a+b+c)
    return I,r
def build(angs):
    pts=[np.array([np.cos(a),np.sin(a)]) for a in angs]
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
    circs={}
    circs['Omega']=(np.array([0.0,0.0]),1.0)
    for nm,tri in [('wA',(B,C,D)),('wB',(C,D,A)),('wC',(D,A,B)),('wD',(A,B,C))]:
        circs[nm]=incircle(*tri)
    # circles through Q with pairs of vertices/hubs: Miquel circles
    for nm,tri in [('qEAD',(E,A,D)),('qEBC',(E,B,C)),('qFAB',(F,A,B)),('qFCD',(F,C,D))]:
        c,r=circle3(*tri)
        if c is not None: circs[nm]=(c,r)
    pts=dict(A=A,B=B,C=C,D=D,E=E,F=F,P=P,Q=Q)
    return circs,pts
rng=np.random.RandomState(7)
dat=[]
while len(dat)<6:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.35 or max(gaps)>3.4: continue
    r=build(angs)
    if r is None: continue
    circs,pts=r
    if any(np.linalg.norm(pts[k])>1e2 for k in 'EFPQ'): continue
    dat.append((circs,pts))
print('built',len(dat),flush=True)
out=open('tangency_hits.txt','w')
nh=0
names=list(dat[0][0].keys())
for n1,n2 in itertools.combinations(names,2):
    devs=[]
    for circs,pts in dat:
        c1,r1=circs[n1];c2,r2=circs[n2]
        d=np.linalg.norm(c1-c2)
        devs.append(min(abs(d-(r1+r2)),abs(d-abs(r1-r2)))/max(r1+r2,1e-9))
    if max(devs)<1e-9:
        out.write(f'TANGENT {n1} {n2} {max(devs):.1e}\n');nh+=1
print('circle-circle tangencies:',nh,flush=True)
# line tangencies: distance from center to line = radius; lines through hub pairs
hn=['E','F','P','Q','A','B','C','D']
lines=list(itertools.combinations(hn,2))
nh2=0
for cn in names:
    for ln in lines:
        devs=[]
        for circs,pts in dat:
            c,r=circs[cn]
            p1,p2=pts[ln[0]],pts[ln[1]]
            v=p2-p1;n=np.linalg.norm(v)
            if n<1e-9: devs.append(1);continue
            d=abs(np.cross(v,c-p1))/n
            devs.append(abs(d-r)/max(r,1e-9))
        if max(devs)<1e-9:
            out.write(f'LTANG {cn} line{ln} {max(devs):.1e}\n');nh2+=1
print('line tangencies:',nh2,flush=True)
out.close()
