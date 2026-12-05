exec(open("g5scan.py").read().split("if __name__")[0].replace('exec(open("inversion.py").read().split("if False")[0])','exec(open("inversion.py").read().split("if False")[0])'))
import numpy as np
# parametrize quad by angles tA=0,tB,tC,tD; Newton-solve par=0 on tD holding others
def mkquad(ts):
    return [np.array([np.cos(t),np.sin(t)]) for t in ts]
def parval(ts):
    pts=mkquad(ts)
    A,B,C,D=pts
    B1=bisector_foot_on_AC(pts,1);D1=bisector_foot_on_AC(pts,3)
    if B1 is None or D1 is None: return 9
    return np.cross(D1-B,B1-D)
sol=0
for seed in range(200,260):
    rng=np.random.RandomState(seed)
    ts=np.array([0.0,1.4,2.9,4.4])+np.concatenate([[0.0],rng.randn(3)*0.1])
    ts=np.sort(np.concatenate([[0.0],np.mod(rng.rand(3)*2*np.pi,2*np.pi)])) if seed%3==0 else ts
    t0=ts.copy()
    for it in range(80):
        v=parval(ts)
        if abs(v)<1e-13: break
        h=1e-6
        g=np.zeros(4)
        for i in [3]:  # only move tD? underdetermined — move tC,tD
            pass
        # move tB,tC,tD with numerical jacobian, least norm step
        J=[]
        for i in [1,2,3]:
            t2=ts.copy();t2[i]+=h
            J.append((parval(t2)-v)/h)
        J=np.array(J)
        if np.linalg.norm(J)<1e-12: break
        dt=np.linalg.lstsq(np.atleast_2d(J),np.array([-v]),rcond=None)[0]
        for k,i in enumerate([1,2,3]): ts[i]+=dt[k]
    if abs(parval(ts))<1e-10:
        ts=np.sort(ts)
        if np.min(np.diff(np.concatenate([ts,[ts[0]+2*np.pi]])))>0.15:
            pts=mkquad(ts)
            r=analyze_g5(pts)
            if r:
                print('seed',seed,'par','%.1e'%abs(parval(ts)),'O-dev','%.2e'%r[1])
                sol+=1
    if sol>=8: break
print('solutions found:',sol)
