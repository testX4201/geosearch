# general cyclic quad + Japanese incenters lane
import numpy as np
from tangential_scan import lineX, circle3

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)

def build_cyclic(angs):
    # 4 angles on unit circle, ordered
    pts=[np.array([np.cos(a),np.sin(a)]) for a in angs]
    A,B,C,D=pts
    E=lineX(A,B,C,D);F=lineX(B,C,D,A);P=lineX(A,C,B,D)
    if E is None or F is None or P is None: return None
    c1,r1=circle3(E,A,D)
    c2,r2=circle3(E,B,C)
    if c1 is None or c2 is None: return None
    d=c2-c1;dist=np.linalg.norm(d)
    if dist<1e-12: return None
    a=(r1*r1-r2*r2+dist*dist)/(2*dist)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(h2)
    pm=c1+a*d/dist
    perp=np.array([-d[1],d[0]])/dist
    cands=[pm+h*perp,pm-h*perp]
    Q=cands[0] if np.linalg.norm(cands[0]-E)>np.linalg.norm(cands[1]-E) else cands[1]
    IA=incenter(B,C,D);IB=incenter(C,D,A);IC=incenter(D,A,B);ID=incenter(A,B,C)
    HA=B+C+D  # orthocenter of BCD for unit circle centered origin: H=A+B+C vector sum
    HB=C+D+A;HC=D+A+B;HD=A+B+C
    O=np.array([0.0,0.0])
    return dict(A=A,B=B,C=C,D=D,E=E,F=F,P=P,Q=Q,O=O,IA=IA,IB=IB,IC=IC,ID=ID,HA=HA,HB=HB,HC=HC,HD=HD)

def rand_cyclic(rng):
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.35 or max(gaps)>3.4: return None
    return build_cyclic(angs)

if __name__=='__main__':
    rng=np.random.RandomState(1)
    s=None
    while s is None:
        s=rand_cyclic(rng)
    print('built, keys:',sorted(s.keys()))
    # sanity: Japanese theorem — IA IB IC ID form a rectangle: check IA+IC == IB+ID hmm actually rectangle means diagonals bisect: midpoint IAIC = IBID
    m1=(s['IA']+s['IC'])/2;m2=(s['IB']+s['ID'])/2
    print('Japanese rectangle diagonal-midpoint coincidence dev:',np.linalg.norm(m1-m2))
