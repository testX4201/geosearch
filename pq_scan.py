"""Parametric symmetric-pair scan: P,Q on BC with BP=CQ; circle through P,Q internally
tangent to Omega; scan for universal incidences across parameter AND triangles."""
import numpy as np
from tri_mix_scan import norm_tri
from tri_scan import circle3, coll3, incenter, orthocenter, symmedian_pt, foot
import sys

def solve_pq_circle(A,B,C,t):
    """P,Q on BC with BP=CQ=t (fraction of |BC|). circle through P,Q tangent internally to unit circle.
    center on perpendicular bisector of PQ; solve 1-param."""
    v=C-B
    L=np.linalg.norm(v)
    P=B+t*v
    Q=C-t*v
    M=(P+Q)/2  # = midpoint of BC always!
    n=np.array([-v[1],v[0]])/L
    # center = M + s n; |center - P| = r and |center| = 1 - r
    def residual(s):
        c=M+s*n
        r=np.linalg.norm(c-P)
        return np.linalg.norm(c)-(1-r)
    # scan s for sign changes
    sols=[]
    ss=np.linspace(-3,3,200)
    vals=[residual(x) for x in ss]
    for i in range(len(ss)-1):
        if vals[i]*vals[i+1]<0:
            lo,hi=ss[i],ss[i+1]
            for _ in range(80):
                mid=(lo+hi)/2
                if residual(lo)*residual(mid)<=0: hi=mid
                else: lo=mid
            s=(lo+hi)/2
            c=M+s*n
            r=np.linalg.norm(c-P)
            if r>1e-9:
                sols.append((c,r))
    return P,Q,sols

def main():
    rng=np.random.RandomState(int(sys.argv[1]) if len(sys.argv)>1 else 5)
    # for fixed triangle sample multiple t; check: does tangency point X(t) trace relations?
    # universal incidence candidate scan: for each (tri,t) compute X and test lines XA/Xfixed
    data=[]
    tries=0
    while len(data)<8 and tries<300:
        tries+=1
        q=norm_tri(rng)
        A,B,C=q
        for t in (0.15,0.3):
            P,Q,sols=solve_pq_circle(A,B,C,t)
            if not sols: continue
            c,r=sols[0]
            cn=np.linalg.norm(c)
            X=c/cn
            data.append(dict(A=A,B=B,C=C,P=P,Q=Q,X=X,c=c,r=r,t=t))
    print('solutions found:',len(data))
    if len(data)<4: return
    # probe: does line XA pass through fixed point? test concurrence across the family per triangle
    # simpler probe: collinearity of X with fixed triangle centers across all data
    for nm,pt in [('A',None),('O',np.array([0.0,0.0]))]:
        pass
    # test: angle or position stats of X — does X,P,Ma collinear?
    for probe,nm in [
        (lambda d:coll3(d['X'],d['P'],(d['B']+d['C'])/2),'X,P,Ma'),
        (lambda d:coll3(d['X'],d['P'],d['A']),'X,P,A'),
        (lambda d:coll3(d['X'],d['Q'],d['A']),'X,Q,A'),
        (lambda d:coll3(d['X'],d['P'],np.array([0.0,0.0])),'X,P,O'),
    ]:
        rs=[probe(d) for d in data]
        print(nm,'max %.2e med %.2e'%(max(rs),sorted(rs)[len(rs)//2]))

if __name__=='__main__':
    main()
