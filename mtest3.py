exec(open("inversion.py").read().split("if False")[0])
import numpy as np
def gen_harmonic(seed,n=6):
    rng=np.random.RandomState(seed)
    out=[]
    tries=0
    while len(out)<n and tries<n*200:
        tries+=1
        arcs=np.sort(rng.rand(3)*4.2+0.6)
        tB=arcs[0];tC=arcs[0]+arcs[1]
        if tC>5.8: continue
        A=np.array([1.0,0.0]);B=np.array([np.cos(tB),np.sin(tB)]);C=np.array([np.cos(tC),np.sin(tC)])
        AB=np.linalg.norm(B-A);BC=np.linalg.norm(C-B)
        def f(t):
            D=np.array([np.cos(t),np.sin(t)])
            return AB*np.linalg.norm(D-C)-BC*np.linalg.norm(D-A)
        ts=np.linspace(tC+0.3,2*np.pi-0.3,300)
        vals=[f(t) for t in ts]
        sol=None
        for i in range(len(ts)-1):
            if vals[i]==0 or vals[i]*vals[i+1]<0:
                lo,hi=ts[i],ts[i+1]
                for _ in range(60):
                    mid=(lo+hi)/2
                    if f(lo)*f(mid)<=0: hi=mid
                    else: lo=mid
                sol=(lo+hi)/2
                break
        if sol is None: continue
        D=np.array([np.cos(sol),np.sin(sol)])
        out.append([A,B,C,D])
    return out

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

hq=gen_harmonic(8,5)
for pts in hq[1:2]:
    print('harmonic quad scan:')
    for sigma in [240,270,300]:
        bests=[]
        for angP in np.linspace(100,165,14):
            angQ=sigma-angP
            if angQ<60 or angQ>170: continue
            r=analyze(pts,angP,angQ)
            if r is None: continue
            out,P,Q,X,Y=r
            bests.append(min(out.values()))
        print('sigma',sigma,'best %.4f worst %.3f n %d'%(min(bests),max(bests),len(bests)) if bests else 'empty')
# also scan where recognition EXACT for single isolated positions — those aren't theorems but check manifold-zero
