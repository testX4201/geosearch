"""Robust Newton-based mixtilinear solver: circle tangent internally to unit circle and
tangent to lines AB, AC (or rays). Returns all distinct solutions."""
import numpy as np

def solve_mixt(A,B,C,iters=200):
    """circle tangent to lines AB,AC and internally tangent to unit circle. Newton on (x,y,r)."""
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        return np.array([a/n,b/n,c/n])
    l1=lnform(A,B);l2=lnform(A,C)
    def resid(x):
        c=x[:2];r=x[2]
        return np.array([l1[0]*c[0]+l1[1]*c[1]+l1[2]-r*1.0,  # signed — will cover signs via starts
                         l2[0]*c[0]+l2[1]*c[1]+l2[2]-r*1.0,
                         np.linalg.norm(c)-(1-r)])
    sols=[]
    mid=(B+C)/2
    starts=[]
    for t in (0.3,0.55,0.8):
        base=A*(1-t)+mid*t*0.5
        for r in (0.15,0.5):
            starts.append(np.array([base[0],base[1],r]))
    starts.append(np.array([0.0,0.0,0.4]))
    # need signed distance variants: try all 4 sign combos by transforming equations
    outs=[]
    for s1 in (1,-1):
        for s2 in (1,-1):
            def resid2(x,s1=s1,s2=s2):
                c=x[:2];r=x[2]
                return np.array([s1*(l1[0]*c[0]+l1[1]*c[1]+l1[2])-r,
                                 s2*(l2[0]*c[0]+l2[1]*c[1]+l2[2])-r,
                                 np.linalg.norm(c)-(1-r)])
            for x0 in starts:
                x=x0.copy()
                ok=False
                for it in range(iters):
                    r=resid2(x)
                    if np.max(np.abs(r))<1e-13: ok=True;break
                    eps=1e-7
                    J=np.zeros((3,3))
                    for j in range(3):
                        e=np.zeros(3);e[j]=eps
                        J[:,j]=(resid2(x+e)-r)/eps
                    try: step=np.linalg.solve(J,r)
                    except Exception: break
                    if np.linalg.norm(step)>0.5: step*=0.5/np.linalg.norm(step)
                    x=x-step
                else:
                    continue
                r=resid2(x)
                if np.max(np.abs(r))>1e-9: continue
                if x[2]<1e-6 or x[2]>2: continue
                if np.linalg.norm(x[:2])>1.2: continue
                if not any(np.linalg.norm(x[:2]-t[:2])<1e-7 and abs(x[2]-t[2])<1e-7 for t in outs):
                    outs.append(x)
    return outs

def pick_mixtincircle(sols,A,B,C):
    """true A-mixtilinear incircle: touchpoints on segments AB,AC between vertices, small."""
    def lnform(X,Y):
        v=Y-X
        return v
    best=None
    for s in sols:
        c=s[:2]
        from tri_scan import foot
        f1=foot(c,A,B);f2=foot(c,A,C)
        v1=B-A;v2v=C-A
        p1=((f1-A)@v1)/(v1@v1);p2=((f2-A)@v2v)/(v2v@v2v)
        if 0.05<p1<0.95 and 0.05<p2<0.95:
            if best is None or s[2]<best[2]: best=s
    return best
