"""Mirror-paired second-intersection collinearity scan (supervisor template 1)."""
import numpy as np
from itertools import combinations
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool

def cc_isect(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12: return None
    a=(dd*dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(max(h2,0))
    m=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return m+h*perp, m-h*perp

def second_isect(c1,r1,c2,r2,shared):
    r=cc_isect(c1,r1,c2,r2)
    if r is None: return None
    p,q=r
    return q if np.linalg.norm(p-shared)<1e-7 else p

def circle_line_second(c,r,P,Q,through):
    """second intersection of circle (c,r) with line PQ, given one intersection 'through'"""
    d=Q-P;d=d/np.linalg.norm(d)
    foot=P+np.dot(c-P,d)*d
    # reflection of 'through' across the perpendicular diameter line
    refl=2*foot-through
    return refl

def build(A,B,C):
    p=build_feur_pool(A,B,C)
    if p is None or len(p)<20: return None
    centers=['H','I','O','G','K','N']
    centers=[c for c in centers if c in p]
    mp={}
    for X in centers:
        # P = second isect of circle (A,C,X) with line AB; Q mirror
        cACX,rACX=circle3(A,C,p[X])
        cABX,rABX=circle3(A,B,p[X])
        if cACX is None or cABX is None: continue
        P=circle_line_second(cACX,rACX,A,B,A)
        Q=circle_line_second(cABX,rABX,A,C,A)
        if P is None or Q is None: continue
        if np.linalg.norm(P)>1e4 or np.linalg.norm(Q)>1e4: continue
        mp['P'+X]=P;mp['Q'+X]=Q
    out=dict(p);out.update(mp)
    # second intersections of mirror-paired circles: (X,PX,S) x (X,QX,R)
    si={}
    ks=list(mp.keys())
    for X in centers:
        if 'P'+X not in mp: continue
        for S in centers:
            for R in centers:
                if S==R: continue
                t1=(X,'P'+X,S);t2=(X,'Q'+X,R)
                try:
                    c1,r1=circle3(p[X],mp['P'+X],p[S])
                    c2,r2=circle3(p[X],mp['Q'+X],p[R])
                except Exception: continue
                if c1 is None or c2 is None: continue
                Z=second_isect(c1,r1,c2,r2,p[X])
                if Z is None or np.linalg.norm(Z)>1e4: continue
                si['Z%s%s%s'%(X,S,R)]=Z
    out.update(si)
    return out,list(si.keys())

def main():
    rng=np.random.RandomState(11)
    worlds=[];sikeys=None
    tries=0
    while len(worlds)<6 and tries<200:
        tries+=1
        q=norm_tri(rng)
        r=build(*q)
        if r is None: continue
        w,sk=r
        if len(sk)<10: continue
        worlds.append((w,sk))
    print('worlds:',len(worlds),flush=True)
    if len(worlds)<4: return
    # use common si keys
    common=set(worlds[0][1])
    for w,sk in worlds[1:]: common&=set(sk)
    common=sorted(common)
    print('common si:',len(common),flush=True)
    # collinearity scan: si-object Z with two pool points; or Z on classical lines
    lines=[('A','H'),('A','I'),('O','H'),('O','I'),('B','C'),('A','K'),('O','K')]
    hits=[]
    w0=worlds[0][0]
    for zk in common:
        for ln,(x,y) in [(l,(l[0],l[1])) for l in lines]:
            if x not in w0 or y not in w0: continue
            if coll3(w0[zk],w0[x],w0[y])<1e-8:
                ok=True
                for w,sk in worlds[1:]:
                    if zk not in w or coll3(w[zk],w[x],w[y])>1e-7: ok=False;break
                if ok:
                    hits.append((zk,x,y))
                    print('COLL',zk,'on',x+y,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
