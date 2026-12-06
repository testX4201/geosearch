# replay GeoGen configs numerically and verify theorems
import numpy as np
from tangential_scan import lineX, circle3

def circumcenter(A,B,C):
    return circle3(A,B,C)
def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def orthocenter(A,B,C):
    c,r=circle3(A,B,C)
    return A+B+C-2*c  # reflection trick: H = A+B+C-2O only for circumcenter at hmm — actually H = A+B+C-2*O is wrong; correct: H = A+B+C-2O hmm no — for circumcenter O: H = A+B+C-2O? Let me be careful: vectors from circumcenter O as origin: H = A+B+C. So H_abs = (A-O)+(B-O)+(C-O)+O = A+B+C-2O. YES correct.
def midpoint(A,B):
    return (A+B)/2
def arcmidpoint(X,Y,Z):
    # midpoint of arc YZ hmm — ambiguous signature. MidpointOfArc(F,E,G) — arc midpoint of arc EG hmm not containing F? approximate: on circumcircle of F,E,G, the point on perpendicular bisector of E,G hmm — implement as: circumcenter c; mid angle of E,G on circle, choose side not containing F hmm — complex, skip for now
    raise NotImplementedError
def perpproj(P,A,B):
    v=B-A;n=np.linalg.norm(v)
    t=np.dot(P-A,v)/(n*n)
    return A+t*v
def reflect_line(P,A,B):
    f=perpproj(P,A,B)
    return 2*f-P
def second_intersect_circle_line(X,Y,P1,P2):
    # second intersection of line XY with circle through hmm — ambiguous: circle through P1,P2 needs a third point. GeoGen semantics: probably circle with diameter or through 2 pts +center? skip
    raise NotImplementedError

def parse_config(cfgtext):
    # returns dict of constructor instructions
    lines=[l.strip() for l in cfgtext.split('\n') if '=' in l or ':' in l]
    return lines

def build(config_lines, base_pts):
    env=dict(base_pts)
    for ln in config_lines:
        if '=' not in ln: continue
        lhs,rhs=ln.split('=',1)
        lhs=lhs.strip();rhs=rhs.strip()
        try:
            name,args=rhs.split('(',1)
            args=args.rsplit(')',1)[0]
            pts=[a.strip() for a in args.split(',')]
            P=[env[a] for a in pts]
            if name=='IntersectionOfLinesFromPoints':
                env[lhs]=lineX(P[0],P[1],P[2],P[3])
            elif name=='Incenter':
                env[lhs]=incenter(*P[:3])
            elif name=='Circumcenter':
                c,r=circle3(*P[:3])
                env[lhs]=c
            elif name=='Orthocenter':
                c,r=circle3(*P[:3])
                env[lhs]=P[0]+P[1]+P[2]-2*c
            elif name=='Midpoint':
                env[lhs]=(P[0]+P[1])/2
            elif name=='PerpendicularProjectionOnLineFromPoints':
                env[lhs]=perpproj(P[0],P[1],P[2])
            elif name=='ReflectionInLineFromPoints':
                env[lhs]=reflect_line(P[0],P[1],P[2])
            elif name=='PerpendicularBisector':
                # returns a LINE not a point — handle as marker
                env[lhs]=('line_pb',P[0],P[1])
            elif name=='SecondIntersectionOfCircleAndLineFromPoints':
                env[lhs]=None  # unsupported — mark invalid
            else:
                env[lhs]=None
        except Exception:
            env[lhs]=None
    return env
