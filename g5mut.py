exec(open("g5scan.py").read().split("if __name__")[0])
import numpy as np
def parval_r(ts,r1,r2):
    pts=[np.array([np.cos(t),np.sin(t)]) for t in ts]
    A,B,C,D=pts
    B1=A+(C-A)*r1;D1=A+(C-A)*r2
    return np.cross(D1-B,B1-D)
def devval_r(ts,r1,r2):
    pts=[np.array([np.cos(t),np.sin(t)]) for t in ts]
    r=analyze_g5(pts,mode='r',r1=r1,r2=r2)
    return r[1] if r else 9
# for fixed non-half ratios, solve par=0, measure dev
for (r1,r2) in [(0.3,0.7),(0.7,0.3),(0.4,0.6),(0.25,0.75),(0.3,0.5),(0.2,0.4)]:
    sols=0
    for seed in range(300,330):
        rng=np.random.RandomState(seed)
        ts=np.sort(np.concatenate([[0.0],rng.rand(3)*5.5+0.2]))
        if np.min(np.diff(np.concatenate([ts,[ts[0]+2*np.pi]])))<0.2: continue
        for it in range(80):
            v=parval_r(ts,r1,r2)
            if abs(v)<1e-13: break
            h=1e-6;J=[]
            for i in [1,2,3]:
                t2=ts.copy();t2[i]+=h
                J.append((parval_r(t2,r1,r2)-v)/h)
            J=np.array(J)
            if np.linalg.norm(J)<1e-12: break
            dt=np.linalg.lstsq(np.atleast_2d(J),np.array([-v]),rcond=None)[0]
            for k,i in enumerate([1,2,3]): ts[i]+=dt[k]
        if abs(parval_r(ts,r1,r2))<1e-10:
            ts=np.sort(ts)
            if np.min(np.diff(np.concatenate([ts,[ts[0]+2*np.pi]])))<0.15: continue
            d=devval_r(ts,r1,r2)
            if sols<3: print('r',r1,r2,'seed',seed,'O-dev %.2e'%d)
            sols+=1
    print('ratios',r1,r2,'nsol',sols)
