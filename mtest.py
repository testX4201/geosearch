exec(open("inversion.py").read().split("if False")[0])
import numpy as np

def bisect_pt_inside(V1,V2,angdeg,pts):
    mid=(V1+V2)/2
    d=V2-V1
    L=np.linalg.norm(d)
    perp=np.array([-d[1],d[0]])/L
    h=(L/2)/np.tan(np.radians(angdeg)/2)
    for sgn in [1,-1]:
        P=mid+perp*h*sgn
        if inside_quad(P,pts): return P
    return None

def inside_quad(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        cr=np.cross(b-a,X-a)
        if abs(cr)<1e-11: return False
        s+=1 if cr>0 else -1
    return abs(s)==4

def analyze(pts,angP,angQ):
    A,B,C,D=pts
    P=bisect_pt_inside(B,D,angP,pts)
    Q=bisect_pt_inside(A,C,angQ,pts)
    if P is None or Q is None: return None
    X=lineX(B,Q,D,P)
    Y=lineX(D,Q,B,P)
    if X is None or Y is None: return None
    out={}
    out['PX=PB']=abs(np.linalg.norm(X-P)-np.linalg.norm(B-P))
    out['PY=PB']=abs(np.linalg.norm(Y-P)-np.linalg.norm(B-P))
    out['QX=QA']=abs(np.linalg.norm(X-Q)-np.linalg.norm(A-Q))
    out['QY=QA']=abs(np.linalg.norm(Y-Q)-np.linalg.norm(A-Q))
    return out,P,Q,X,Y

gq=gen_cyc(4,5)
pts=gq[0]
for sigma in [240,270,300,330]:
    worst=0;n=0;best=9
    for angP in np.linspace(100,165,14):
        angQ=sigma-angP
        if angQ<60 or angQ>170: continue
        r=analyze(pts,angP,angQ)
        if r is None: continue
        out,P,Q,X,Y=r
        worst=max(worst,out['PX=PB'])
        best=min(best,out['PX=PB'])
        n+=1
    print('sigma',sigma,'PX=PB worst %.3f best %.3f n %d'%(worst,best,n) if n else 'empty')
