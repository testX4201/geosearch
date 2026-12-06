import numpy as np
from itertools import combinations
from tangential_scan import lineX, circle3
def build_bicentric(g1,g2,base=0.3):
    g3=np.pi-g1;g4=np.pi-g2
    a1=base;a2=a1+g1;a3=a2+g2;a4=a3+g3
    K=np.array([np.cos(a1),np.sin(a1)])
    L=np.array([np.cos(a2),np.sin(a2)])
    M=np.array([np.cos(a3),np.sin(a3)])
    N=np.array([np.cos(a4),np.sin(a4)])
    def tinter(p1,p2):
        Mm=np.array([[p1[0],p1[1]],[p2[0],p2[1]]])
        try: return np.linalg.solve(Mm,np.array([1.0,1.0]))
        except: return None
    A=tinter(N,K);B=tinter(K,L);C=tinter(L,M);D=tinter(M,N)
    I=np.zeros(2)
    if any(v is None for v in (A,B,C,D)): return None
    E=lineX(A,B,C,D);F=lineX(B,C,D,A);P=lineX(A,C,B,D)
    if E is None or F is None or P is None: return None
    def circle_inter2(c1,r1,c2,r2,avoid):
        dd=c2-c1;dist=np.linalg.norm(dd)
        if dist>r1+r2+1e-9 or dist<abs(r1-r2)-1e-9 or dist<1e-12: return None
        a=(r1*r1-r2*r2+dist*dist)/(2*dist)
        h2=max(r1*r1-a*a,0)
        pm=c1+a*dd/dist
        perp=np.array([-dd[1],dd[0]])/dist*np.sqrt(h2)
        for cand in (pm+perp,pm-perp):
            if np.linalg.norm(cand-avoid)>1e-7: return cand
        return pm+perp
    c1,r1=circle3(E,A,D);c2,r2=circle3(E,B,C)
    if c1 is None or c2 is None: return None
    Q=circle_inter2(c1,r1,c2,r2,E)
    if Q is None or not np.all(np.isfinite(Q)): return None
    O,R=circle3(A,B,C)
    if O is None: return None
    return dict(A=A,B=B,C=C,D=D,I=I,K=K,L=L,M=M,N=N,E=E,F=F,P=P,Q=Q,O=O)
