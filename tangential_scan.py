import numpy as np
from itertools import combinations

def tangential_quad(angs):
    tp=[np.array([np.cos(a),np.sin(a)]) for a in angs]
    def tangent_inter(t1,t2):
        p1,p2=tp[t1],tp[t2]
        M=np.array([p1,p2])
        return np.linalg.solve(M,np.array([1.0,1.0]))
    K,L,M,N=tp
    A=tangent_inter(3,0);B=tangent_inter(0,1);C=tangent_inter(1,2);D=tangent_inter(2,3)
    return A,B,C,D,K,L,M,N

def lineX(P1,P2,P3,P4):
    d=P2-P1;e=P4-P3
    Mm=np.array([[d[0],-e[0]],[d[1],-e[1]]])
    if abs(np.linalg.det(Mm))<1e-10: return None
    s,t=np.linalg.solve(Mm,P3-P1)
    return P1+s*d

def circle3(p1,p2,p3):
    Z=np.array([[p1[0],p1[1],1],[p2[0],p2[1],1],[p3[0],p3[1],1]])
    if abs(np.linalg.det(Z))<1e-12: return None,None
    rhs=-np.array([p1@p1,p2@p2,p3@p3])
    f,g,h=np.linalg.solve(Z,rhs)
    return np.array([-f/2,-g/2]),np.sqrt((f*f+g*g)/4-h)

def circle_inter(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12: return []
    a=(r1*r1-r2*r2+dd*dd)/(2*dd)
    hh=r1*r1-a*a
    if hh<0: return []
    h=np.sqrt(max(hh,0))
    pm=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return [pm+h*perp,pm-h*perp]

def build_seeds(angs):
    A,B,C,D,K,L,M,N=tangential_quad(angs)
    I=np.array([0.0,0.0])
    E=lineX(A,B,C,D);F=lineX(B,C,D,A);P=lineX(A,C,B,D)
    if any(x is None for x in (E,F,P)): return None
    c1,r1=circle3(E,A,D);c2,r2=circle3(E,B,C)
    if c1 is None or c2 is None: return None
    ints=circle_inter(c1,r1,c2,r2)
    if len(ints)<2: return None
    Q=ints[0] if np.linalg.norm(ints[1]-E)<np.linalg.norm(ints[0]-E) else ints[1]
    seeds={'A':A,'B':B,'C':C,'D':D,'I':I,'K':K,'L':L,'M':M,'N':N,'E':E,'F':F,'P':P,'Q':Q}
    if any(not np.all(np.isfinite(v)) for v in seeds.values()): return None
    if max(np.linalg.norm(v) for v in seeds.values())>1e4: return None
    return seeds

def scan_batch(nquads=20, seed0=0):
    rng=np.random.RandomState(seed0)
    quadlist=[]
    while len(quadlist)<nquads:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.35 or max(gaps)>3.6: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    print('built',len(quadlist),'tangential quads')
    # depth-1: lines through seed pairs -> intersections with other lines
    names=list(quadlist[0].keys())
    pairs=list(combinations(names,2))
    # test all collinear triples among seeds across ALL quads
    hits=[]
    for t1,t2,t3 in combinations(names,3):
        devs=[]
        for seeds in quadlist[:8]:
            P1,P2,P3=seeds[t1],seeds[t2],seeds[t3]
            v1=P2-P1;v2=P3-P1
            n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
            if n1<1e-9 or n2<1e-9: devs=None;break
            devs.append(abs(np.cross(v1,v2))/n1/n2)
        if devs and max(devs)<1e-10:
            hits.append(('collinear',t1,t2,t3,max(devs)))
    print('exact collinear seed-triples across all quads:',len(hits))
    for h in hits: print('  ',h)
    return quadlist

if __name__=='__main__':
    scan_batch()
