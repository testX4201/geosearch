# analyze all metascan systems: fp64 solve, classify collapse/distinct
import pickle,numpy as np,itertools
def gen1(seed):
    rng=np.random.default_rng(seed)
    tB=rng.random()*1.6+0.5;tC=tB+rng.random()*1.6+0.5
    lo,hi=tC+0.05,2*np.pi-0.05
    def chord(a,b):return 2*np.sin(abs(b-a)/2)
    for _ in range(200):
        mid=(lo+hi)/2
        if chord(0,tB)*chord(tC,mid)-chord(tB,tC)*chord(mid,2*np.pi)>0:hi=mid
        else:lo=mid
    ts=[0,tB,tC,(lo+hi)/2]
    return [np.array([np.cos(t),np.sin(t)]) for t in ts]
def ang(p,v,q):
    d1=p-v;d2=q-v
    n1,n2=np.linalg.norm(d1),np.linalg.norm(d2)
    if n1<1e-12 or n2<1e-12:return np.nan
    return np.arccos(np.clip((d1@d2)/n1/n2,-1,1))
def inside(X,pts):
    s=[]
    for i in range(4):
        p1,p2=pts[i],pts[(i+1)%4]
        s.append((p2[0]-p1[0])*(X[1]-p1[1])-(p2[1]-p1[1])*(X[0]-p1[0]))
    return all(x>1e-9 for x in s) or all(x<-1e-9 for x in s)
def slotang(slot,X,V):
    vv,oo=slot
    return ang(X,V[vv],V[oo])
def solve_sys(A,B,C,D,c1,c2):
    def resid(X):
        V={'A':A,'B':B,'C':C,'D':D,'X':X}
        r1=slotang(c1[0],X,V)-slotang(c1[1],X,V)
        r2=slotang(c2[0],X,V)-slotang(c2[1],X,V)
        return np.array([0.0 if np.isnan(r1) else r1,0.0 if np.isnan(r2) else r2])
    best=None
    for sx,sy in [(0.2,0.2),(-0.2,0.2),(0.2,-0.2),(-0.2,-0.2),(0,0),(0.4,0),(0,0.4),(-0.4,0),(0,-0.4),(0.3,0.3),(0.3,-0.3),(-0.3,0.3)]:
        X=np.array([float(sx),float(sy)])
        for it in range(400):
            r=resid(X)
            if abs(r).max()<1e-12:break
            h=1e-8
            J=np.column_stack([(resid(X+np.array([h,0.]))-r)/h,(resid(X+np.array([0.,h]))-r)/h])
            if np.isnan(J).any():break
            try:step=np.linalg.solve(J,-r)
            except:break
            if np.linalg.norm(step)>0.25:step*=0.25/np.linalg.norm(step)
            X=X+step
        r=resid(X)
        if abs(r).max()<1e-8 and not np.isnan(X).any() and inside(X,[A,B,C,D]):
            return X
    return None
def line_dist(X,P1,P2):
    d=P2-P1
    if np.linalg.norm(d)<1e-12:return 99
    return abs((X[0]-P1[0])*d[1]-(X[1]-P1[1])*d[0])/np.linalg.norm(d)
found=pickle.load(open('/tmp/metascan2.pkl','rb'))
rows=[]
for c1,c2,strong in found:
    # verify on 3 harmonic seeds
    verts=0;onac=0;onbd=0;exact=0;n=0
    for seed in range(3):
        A,B,C,D=gen1(seed)
        X=solve_sys(A,B,C,D,c1,c2)
        if X is None:continue
        n+=1
        s=np.degrees(ang(B,X,A)+ang(D,X,C))
        if abs(s-180)<0.01:exact+=1
        if line_dist(X,A,C)<1e-4:onac+=1
        if line_dist(X,B,D)<1e-4:onbd+=1
    def fmtc(c):return 'ang%sX%s=ang%sX%s'%(c[0][0],c[0][1],c[1][0],c[1][1])
    rows.append((fmtc(c1),fmtc(c2),n,exact,onac,onbd))
print('system | interior-sols | exact180 | onAC | onBD')
for r in rows:
    print('%-26s %-26s sols %d exact %d onAC %d onBD %d'%r)
