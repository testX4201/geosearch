"""B-C-symmetric triangle theorem scan. Random triangles, rich center/cevian object pool,
scan collinear triples + concyc quadruples, post-filter for B-C-symmetry."""
import numpy as np
from itertools import combinations
from collections import defaultdict
import sys

def lineX(P1,P2,P3,P4):
    v1=P2-P1;v2=P4-P3
    A=np.array([[v1[0],-v2[0]],[v1[1],-v2[1]]])
    det=np.linalg.det(A)
    if abs(det)<1e-11: return None
    b=P3-P1
    t=(b[0]*A[1,1]-A[0,1]*b[1])/det
    return P1+t*v1

def circle3(p1,p2,p3):
    Z=np.array([[p1[0],p1[1],1],[p2[0],p2[1],1],[p3[0],p3[1],1]])
    if abs(np.linalg.det(Z))<1e-12: return None,None
    rhs=-np.array([p1@p1,p2@p2,p3@p3])
    f,g,h=np.linalg.solve(Z,rhs)
    return np.array([-f/2,-g/2]),np.sqrt(max((f*f+g*g)/4-h,0))

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)

def excenter(A,B,C,which):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    which=which.lower()
    if which=='a': return (-a*A+b*B+c*C)/(-a+b+c)
    if which=='b': return (a*A-b*B+c*C)/(a-b+c)
    return (a*A+b*B-c*C)/(a+b-c)

def foot(P,X,Y):
    v=Y-X
    n=v@v
    if n<1e-14: return None
    t=((P-X)@v)/n
    return X+t*v

def orthocenter(A,B,C):
    v1=C-B;v2=C-A
    n1=np.array([-v1[1],v1[0]]);n2=np.array([-v2[1],v2[0]])
    M=np.column_stack([n1,-n2])
    det=M[0,0]*M[1,1]-M[0,1]*M[1,0]
    if abs(det)<1e-12: return None
    b=B-A
    t=(b[0]*M[1,1]-M[0,1]*b[1])/det
    return A+t*n1

def symmedian_pt(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    w=np.array([a*a,b*b,c*c])
    return (w[0]*A+w[1]*B+w[2]*C)/w.sum()

def coll3(A,B,C):
    v1=B-A;v2=C-A
    n1=np.hypot(*v1)
    if n1<1e-12: return 99
    return abs(np.cross(v1,v2))/n1

def colarea(A,B,C): return abs(np.cross(B-A,C-A))/2
def oncir(P,c,r): return abs(np.linalg.norm(P-c)-r)/max(r,1e-9)

def build_tri_pool(A,B,C):
    p={'A':A,'B':B,'C':C}
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    p['O'],p['rOm']=circle3(A,B,C) if circle3(A,B,C)[0] is not None else (None,None)
    if p['O'] is None: return None
    p['H']=orthocenter(A,B,C)
    p['I']=incenter(A,B,C)
    p['G']=(A+B+C)/3
    p['K']=symmedian_pt(A,B,C)
    p['N']=(p['O']+p['H'])/2  # ninepoint center
    for w,nm in (('a','Ia'),('b','Ib'),('c','Ic')):
        p[nm]=excenter(A,B,C,w)
    # midpoints
    p['Ma']=(B+C)/2;p['Mb']=(A+C)/2;p['Mc']=(A+B)/2
    # altitude feet
    p['Ha']=foot(p['H']*0+A,B,C)  # foot from A
    p['Ha']=foot(A,B,C);p['Hb']=foot(B,A,C);p['Hc']=foot(C,A,B)
    # incircle touchpoints
    p['Ta']=foot(p['I'],B,C);p['Tb']=foot(p['I'],A,C);p['Tc']=foot(p['I'],A,B)
    # bisector feet on sides
    def bisfoot(V,X,Y):
        # intersection of bisector from V with opposite side XY
        I=p['I']
        return lineX(V,I,X,Y)
    p['Wa']=bisfoot(A,B,C);p['Wb']=bisfoot(B,A,C);p['Wc']=bisfoot(C,A,B)
    # Gergonne point: cevians A-Ta concurrent
    p['Ge']=lineX(A,p['Ta'],B,p['Tb'])
    # Nagel: excircle touchpoints on sides: foot of Ia? nagel cevians — use extouch points
    def extouch(X,Y,exc):
        return foot(exc,X,Y)
    p['Ja']=foot(p['Ia'],B,C);p['Jb']=foot(p['Ib'],A,C);p['Jc']=foot(p['Ic'],A,B)
    p['Na']=lineX(A,p['Ja'],B,p['Jb'])
    # reflections of H in sides (on circumcircle)
    def reflH(X,Y):
        f=foot(p['H'],X,Y)
        return 2*f-p['H'] if f is not None else None
    p['Ha2']=reflH(B,C);p['Hb2']=reflH(A,C);p['Hc2']=reflH(A,B)
    # midpoints of AH,BH,CH (Euler points on ninepoint circle)
    p['Ea']=(A+p['H'])/2;p['Eb']=(B+p['H'])/2;p['Ec']=(C+p['H'])/2
    # orthic triangle centers
    if all(p[k] is not None for k in ('Ha','Hb','Hc')):
        p['Horthic']=orthocenter(p['Ha'],p['Hb'],p['Hc'])
        p['Iorthic']=incenter(p['Ha'],p['Hb'],p['Hc'])
        corthic,rr=circle3(p['Ha'],p['Hb'],p['Hc'])
        if corthic is not None: p['cOrthic']=corthic
    # excentral triangle centers
    cexc,rrexc=circle3(p['Ia'],p['Ib'],p['Ic'])
    if cexc is not None: p['cExc']=cexc
    p['Iexc']=incenter(p['Ia'],p['Ib'],p['Ic'])
    p['Hexc']=orthocenter(p['Ia'],p['Ib'],p['Ic'])
    # circumcenters of corner triangles BIC etc
    for nm,(x,y,z) in {'cBIC':('B','I','C'),'cAIB':('A','I','B'),'cAIC':('A','I','C'),
                       'cBHC':('B','H','C'),'cAHB':('A','H','B'),'cAHC':('A','H','C')}.items():
        cc,rr=circle3(p[x],p[y],p[z])
        if cc is not None: p[nm]=cc
    # incenters of subtriangles
    for nm,(x,y,z) in {'iBIC':('B','I','C'),'iAIC':('A','I','C'),'iAIB':('A','I','B'),
                       'iBHC':('B','H','C'),'iAHC':('A','H','C'),'iAHB':('A','H','B')}.items():
        p[nm]=incenter(p[x],p[y],p[z])
    return {k:v for k,v in p.items() if v is not None and isinstance(v,np.ndarray) and np.all(np.isfinite(v)) and np.linalg.norm(v)<1e4}

# B-C symmetry: swap roles of B,C in key names
def swapBC(k):
    # swap letters B<->C in the key except leading object-type prefix handling; crude: swap all 'B'/'C'
    return k.replace('B','\x00').replace('C','B').replace('\x00','C')
def symmetric_tuple(t):
    return sorted(swapBC(k) for k in t)==sorted(t)

def randtri(rng):
    while True:
        A=rng.randn(2)*2;B=rng.randn(2)*2+np.array([3,1]);C=rng.randn(2)*2+np.array([-2,3])
        a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
        if min(a,b,c)<1.5: continue
        # scalene check
        if min(abs(a-b),abs(b-c),abs(a-c))<0.4: continue
        if colarea(A,B,C)<1.5: continue
        return A,B,C

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    while len(worlds)<15:
        A,B,C=randtri(rng)
        p=build_tri_pool(A,B,C)
        if p and len(p)>40: worlds.append(p)
    print('worlds:',len(worlds),[len(w) for w in worlds][:3],flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    # collinear funnel
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    print('stage1 coll (B-C symmetric):',len(cands),flush=True)
    out=[]
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:40]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc funnel
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple(qt): continue
        pts=[p0[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: continue
        if oncir(pts[3],c0,r0)<3e-5: cands4.append(qt)
    print('stage1 concyc:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            pts=[w[k] for k in qt]
            c0,r0=circle3(pts[0],pts[1],pts[2])
            if c0 is None or r0<0.05 or r0>200 or colarea(pts[0],pts[1],pts[2])<1e-3: break
            rs.append(oncir(pts[3],c0,r0))
        else:
            if len(rs)==len(worlds):
                mx=max(rs)
                if mx<1e-9: out4.append(('CONCYC',mx,qt))
    print('CONFIRMED concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:40]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
