# ISL 2023 G3 template validation + mutation scan
exec(open('inversion.py').read().split("if __name__")[0])
import numpy as np, time

def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))

def solve_g3(pts,nstarts=30):
    A,B,C,D=pts
    def resid(X):
        return np.array([
            angat(A,D,B)-angat(C,X,D),   # ang ADB = ang CPD
            angat(A,D,X)-angat(X,C,B)    # ang ADP = ang PCB
        ])
    best=None;bn=9
    rng=np.random.RandomState(0)
    M=np.mean(np.array(pts),0)
    for t in range(nstarts):
        X=M+rng.rand(2)*0.8-0.4
        for it in range(60):
            r=resid(X)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(X+e)-r)/h
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            X=X-step
        r=resid(X)
        if max(abs(r))<1e-9:
            # inside test
            s=0
            for i in range(4):
                a=pts[i];b=pts[(i+1)%4]
                c=np.cross(b-a,X-a)
                s+=1 if c>0 else -1
            if abs(s)==4 and max(abs(r))<bn:
                bn=max(abs(r));best=X.copy()
    return best

def arcmid(pts):
    # midpoint of arc CD not containing A: on unit circle, angular bisector away from A
    C,D=pts[2],pts[3]
    thC=np.arctan2(C[1],C[0]);thD=np.arctan2(D[1],D[0])
    # arc from C to D counterclockwise not containing A( angle 0)
    thA=0.0
    # try both midpoints, pick the one whose arc doesn't contain A
    d1=(thD-thC)%(2*np.pi)
    mid1=thC+d1/2
    # check if A on this arc
    def onarc(th,t1,t2):
        return (th-t1)%(2*np.pi) <= (t2-t1)%(2*np.pi)+1e-9
    if onarc(thA,thC,thC+d1):
        # A is on this arc; use the other
        mid=(thD+(2*np.pi-d1)/2)%(2*np.pi)
    else:
        mid=mid1
    return np.array([np.cos(mid),np.sin(mid)])

if __name__=='__main__':
    ok=0
    for pts in gen_cyc(5,5):
        X=solve_g3(pts)
        if X is None: print('nosolve');continue
        M=arcmid(pts)
        Q=lineX(pts[0],pts[3],pts[1],pts[2])
        d=coldev(X,M,Q)
        print('concurrency dev %.2e'%d)
