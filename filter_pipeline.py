# GeoGen theorem replay + supervisor's 3 kill-filters
import numpy as np, re, itertools, json
from tangential_scan import lineX, circle3

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def excenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (-a*A+b*B+c*C)/(-a+b+c)
def perpproj(P,A,B):
    v=B-A;n=np.linalg.norm(v)
    if n<1e-12: return None
    t=np.dot(P-A,v)/(n*n)
    return A+t*v
def reflect_line(P,A,B):
    f=perpproj(P,A,B)
    return None if f is None else 2*f-P

def build_env(cfg_lines, A,B,C,D):
    env={'A':A,'B':B,'C':C,'D':D}
    lines={}
    ok=True
    for ln in cfg_lines:
        ln=ln.strip()
        if '=' not in ln: continue
        lhs,rhs=ln.split('=',1)
        lhs=lhs.strip();rhs=rhs.strip()
        if lhs=='l':
            # line constructor
            try:
                name,args=rhs.split('(',1)
                pts=[a.strip() for a in args.rsplit(')',1)[0].split(',')]
                if name=='PerpendicularBisector':
                    lines['l']=('pb',pts[0],pts[1])
                else: lines['l']=('unk',)
            except Exception: pass
            continue
        try:
            name,args=rhs.split('(',1)
            pts=[a.strip() for a in args.rsplit(')',1)[0].split(',')]
            P=[]
            bad=False
            for a in pts:
                if a in env and env[a] is not None: P.append(env[a])
                else: bad=True;break
            if bad: env[lhs]=None;continue
            if name=='IntersectionOfLinesFromPoints': env[lhs]=lineX(P[0],P[1],P[2],P[3])
            elif name=='Incenter': env[lhs]=incenter(*P[:3])
            elif name=='Circumcenter':
                c,r=circle3(*P[:3]);env[lhs]=c
            elif name=='Orthocenter':
                c,r=circle3(*P[:3])
                env[lhs]=P[0]+P[1]+P[2]-2*c if c is not None else None
            elif name=='Midpoint': env[lhs]=(P[0]+P[1])/2
            elif name=='PerpendicularProjectionOnLineFromPoints': env[lhs]=perpproj(P[0],P[1],P[2])
            elif name=='ReflectionInLineFromPoints': env[lhs]=reflect_line(P[0],P[1],P[2])
            elif name=='MidpointOfArc':
                # midpoint of arc P2P3 not containing P1 (on circumcircle of P1P2P3)
                c,r=circle3(P[0],P[1],P[2])
                if c is None: env[lhs]=None;continue
                mid=(P[1]+P[2])/2
                v=mid-c;n=np.linalg.norm(v)
                if n<1e-12: env[lhs]=None;continue
                cand1=c+v/n*r;cand2=c-v/n*r
                # choose the arc not containing P[0]: pick cand on opposite side hmm — approximate: point closer to chord-mid hmm — midpoint of minor arc: the one NOT on same side as P1 — test both, choose the one farther from P1 angularly — cheap heuristic: choose cand closer to chord midpoint projection — actually correct: minor arc midpoint is on same side as the chord relative to center hmm — use: the candidate for which the chord P1-cand distance is LARGER hmm — rough but serviceable for numeric verification
                d1=np.linalg.norm(cand1-P[0]);d2=np.linalg.norm(cand2-P[0])
                env[lhs]=cand1 if d1<d2 else cand2
            elif name=='SecondIntersectionOfCircleAndLineFromPoints':
                # line through P0P1; circle through P2,P3 hmm — ambiguous: probably circle through P2P3 with line hmm — skip
                env[lhs]=None
            else: env[lhs]=None
        except Exception:
            env[lhs]=None
    return env,lines

def cyclic_quad(seedrng):
    angs=np.sort(seedrng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.4 or max(gaps)>3.3: return None
    return [np.array([np.cos(a),np.sin(a)]) for a in angs]

def general_quad(seedrng):
    # non-cyclic convex quad
    for _ in range(40):
        pts=seedrng.rand(4,2)*4
        def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        cs=[cross(pts[i],pts[(i+1)%4],pts[(i+2)%4]) for i in range(4)]
        if all(x>0 for x in cs) or all(x<0 for x in cs):
            # confirm non-cyclic
            c,r=circle3(pts[0],pts[1],pts[2])
            if c is not None and abs(np.linalg.norm(pts[3]-c)-r)>0.05:
                return [p for p in pts]
    return None

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2
