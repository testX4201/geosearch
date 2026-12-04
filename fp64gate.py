# fp64 verification gate: given harmonic/generic object builders and a hit signature, verify exactness in fp64
# usage: from fp64gate import verify_coll, gen_harmonic_cpu
import numpy as np
import itertools

def gen_harmonic_cpu(seed):
    rng=np.random.default_rng(seed)
    tA=0.0
    tB=rng.random()*1.6+0.5
    tC=tB+rng.random()*1.6+0.5
    lo,hi=tC+0.05,tA+2*np.pi-0.05
    def chord(a,b):return 2*np.sin(abs(b-a)/2)
    for _ in range(200):
        mid=(lo+hi)/2
        if chord(tA,tB)*chord(tC,mid)-chord(tB,tC)*chord(mid,tA+2*np.pi)>0:lo=mid
        else:hi=mid
    tD=(lo+hi)/2
    ts=[tA,tB,tC,tD]
    return {v:np.array([np.cos(t),np.sin(t)]) for v,t in zip('ABCD',ts)}

def tangint(U,V):
    a1,b1=U;a2,b2=V
    det=a1*b2-a2*b1
    return np.array([(b2-b1)/det,(a1-a2)/det])

def ccen(p,q,r):
    ax,ay=p;bx,by=q;cx,cy=r
    dd=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/dd
    uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/dd
    return np.array([ux,uy])

def inter2(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    det=d1[0]*d2[1]-d1[1]*d2[0]
    t=((P3-P1)[0]*d2[1]-(P3-P1)[1]*d2[0])/det
    return P1+t*d1

def build_cpu(pts):
    A,B,C,D=pts['A'],pts['B'],pts['C'],pts['D']
    obj=dict(pts);obj['O']=np.array([0.,0.])
    for x,y in itertools.combinations('ABCD',2):
        obj['tg'+x+y]=tangint(pts[x],pts[y])
        obj['mid'+x+y]=(pts[x]+pts[y])/2
    obj['X']=inter2(A,C,B,D);obj['Y']=inter2(A,B,C,D);obj['Z']=inter2(A,D,B,C)
    return obj

def worst_cross(sig,genfn,n=100):
    # sig: tuple of 3 object names; returns worst normalized cross product over n configs
    w=0
    for s in range(n):
        obj=build_cpu(genfn(s))
        try:
            p,q,r=[obj[k] for k in sig]
        except KeyError:
            return None
        cr=abs((q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0]))
        scale=max(abs(q[0]-p[0])+abs(r[1]-p[1])+abs(q[1]-p[1])+abs(r[0]-p[0]),1e-9)
        w=max(w,cr/scale)
    return w
