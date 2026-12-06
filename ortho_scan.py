import numpy as np
from tangential_scan import lineX, circle3
# orthodiagonal quads: diagonals AC perp BD. parametrize: P at origin, A=(a,0),C=(-c,0),B=(0,b),D=(0,-d)
def build_ortho(a,b,c,d,rot=0.0,tx=None):
    A=np.array([a,0.0]);C=np.array([-c,0.0]);B=np.array([0.0,b]);D=np.array([0.0,-d])
    if rot:
        R=np.array([[np.cos(rot),-np.sin(rot)],[np.sin(rot),np.cos(rot)]])
        A,B,C,D=[R@x for x in (A,B,C,D)]
    P=lineX(A,C,B,D)
    E=lineX(A,B,C,D);F=lineX(B,C,D,A)
    if E is None or F is None: return None
    def circle_inter2(c1,r1,c2,r2,avoid):
        dd=c2-c1;dist=np.linalg.norm(dd)
        if dist>r1+r2+1e-9 or dist<abs(r1-r2)-1e-9 or dist<1e-12: return None
        aa=(r1*r1-r2*r2+dist*dist)/(2*dist)
        h2=max(r1*r1-aa*aa,0)
        pm=c1+aa*dd/dist
        perp=np.array([-dd[1],dd[0]])/dist*np.sqrt(h2)
        for cand in (pm+perp,pm-perp):
            if np.linalg.norm(cand-avoid)>1e-7: return cand
        return pm+perp
    c1,r1=circle3(E,A,D);c2,r2=circle3(E,B,C)
    if c1 is None or c2 is None: return None
    Q=circle_inter2(c1,r1,c2,r2,E)
    if Q is None or not np.all(np.isfinite(Q)): return None
    return dict(A=A,B=B,C=C,D=D,E=E,F=F,P=P,Q=Q)
