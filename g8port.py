# G8-port scan: cyclic quad, P on perp bisector of BD inside, Q on perp bisector of AC inside,
# angle-sum coupling, iterated intersections, circumcenter/power structure scan
import numpy as np
exec(open('inversion.py').read().split("if __name__")[0])

def deg(r): return r*180/np.pi

def bisect_pt_inside(V1,V2,angdeg,pts):
    mid=(V1+V2)/2
    d=V2-V1
    L=np.linalg.norm(d)
    perp=np.array([-d[1],d[0]])/L
    h=(L/2)/np.tan(np.radians(angdeg)/2)
    for sgn in [1,-1]:
        P=mid+perp*h*sgn
        if inside_quad(P,pts): return P
    return None

def inside_quad(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        cr=np.cross(b-a,X-a)
        if abs(cr)<1e-11: return False
        s+=1 if cr>0 else -1
    return abs(s)==4

def power(c,r,X):
    return np.linalg.norm(X-c)**2-r*r

def analyze(pts,angP,angQ,verbose=False):
    A,B,C,D=pts
    P=bisect_pt_inside(B,D,angP,pts)
    Q=bisect_pt_inside(A,C,angQ,pts)
    if P is None or Q is None: return None
    # iterated intersections G8-style: lines from vertices through opposite-structure points
    # X = line(B,Q) ∩ line(D,P); Y = line(D,Q) ∩ line(B,P)
    X=lineX(B,Q,D,P)
    Y=lineX(D,Q,B,P)
    if X is None or Y is None: return None
    out={}
    # circumcenter recognition: P circumcenter of BDX? need PX=PB. Q circumcenter of ACY?
    out['PX=PB']=abs(np.linalg.norm(X-P)-np.linalg.norm(B-P))
    out['PY=PB']=abs(np.linalg.norm(Y-P)-np.linalg.norm(B-P))
    out['QX=QA']=abs(np.linalg.norm(X-Q)-np.linalg.norm(A-Q))
    out['QY=QA']=abs(np.linalg.norm(Y-Q)-np.linalg.norm(A-Q))
    # cyclic structures: BPDX-type quads cyclic? B,P,D NOT collinear by construction... check X on circle BPD
    cc=circumcenter(B,P,D)
    out['X-on-BPD']=abs(np.linalg.norm(X-cc)-np.linalg.norm(B-cc)) if cc is not None else 9
    cc2=circumcenter(A,Q,C)
    out['X-on-AQC']=abs(np.linalg.norm(X-cc2)-np.linalg.norm(A-cc2)) if cc2 is not None else 9
    # circles AA_type: G8 circles were vertex+point+intersection: try (A,Q,X),(C,Q,Y) common point structure
    return out,P,Q,X,Y

if __name__=='__main__':
    gq=gen_cyc(4,5)
    pts=gq[0]
    # scan angle grid, look at when circumcenter recognitions small
    print('angle grid scan (one quad):')
    for angP in [100,120,140]:
        row=[]
        for angQ in [100,120,140]:
            r=analyze(pts,angP,angQ)
            if r is None: row.append('n/a');continue
            out,P,Q,X,Y=r
            row.append('%.2f'%out['PX=PB'])
        print('angP',angP,'PX=PB devs at angQ 100/120/140:',row)
