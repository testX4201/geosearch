"""Backward-invention scan: cyclic quad + subtriangle incircles + Miquel world.
Hidden-config couplings: incircle centers/touchpoints of triangles PAB,PBC,PCD,PDA,EBC,EAD,FAB,FCD
scanned against {Q,E,F,P,O} world for exact collinear/concyc incidences."""
import numpy as np, pickle, time, sys
from itertools import combinations

def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(d)<1e-13: return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return np.array([px,py])
def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def foot(P,X,Y):
    v=Y-X;n2=v@v
    if n2<1e-15: return None
    return X+np.dot(P-X,v)/n2*v
def ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return np.array([ux,uy])
def invInCircle(P,r=1.0):
    d2=P@P
    if d2<1e-13: return None
    return P*r*r/d2

def build(A,B,C,D):
    V={'A':A,'B':B,'C':C,'D':D,'O':np.array([0.0,0.0])}
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);P=lineX(A,C,B,D)
    V['E'],V['F'],V['P']=E,F,P
    V['Q']=invInCircle(P) if P is not None else None
    # subtriangle incircles: centers + touchpoints on each side line
    tris={'PAB':('P','A','B'),'PBC':('P','B','C'),'PCD':('P','C','D'),'PDA':('P','D','A'),
          'EBC':('E','B','C'),'EAD':('E','A','D'),'FAB':('F','A','B'),'FCD':('F','C','D')}
    for tn,(x,y,z) in tris.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None or Y is None or Z is None: continue
        ic=incenter(X,Y,Z)
        V['i'+tn]=ic
        # touchpoints: foot of ic onto the three side lines; label by opposite vertex role
        for lbl,(P1,P2) in ((x,(Y,Z)),(y,(X,Z)),(z,(X,Y))):
            fp=foot(ic,P1,P2)
            if fp is not None:
                V['t%s_%s'%(tn,lbl)]=fp
    return V

def randquads(rng,n):
    out=[]
    while len(out)<n:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        out.append([np.array([np.cos(a),np.sin(a)]) for a in angs])
    return out

def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
def circ_batch(X1,X2,X3):
    A,B,C=X1,X2,X3
    d=2*(A[:,0]*(B[:,1]-C[:,1])+B[:,0]*(C[:,1]-A[:,1])+C[:,0]*(A[:,1]-B[:,1]))
    dm=np.where(np.abs(d)<1e-13,1e-13,d)
    a2=(A*A).sum(1);b2=(B*B).sum(1);c2=(C*C).sum(1)
    ux=(a2*(B[:,1]-C[:,1])+b2*(C[:,1]-A[:,1])+c2*(A[:,1]-B[:,1]))/dm
    uy=(a2*(C[:,0]-B[:,0])+b2*(A[:,0]-C[:,0])+c2*(B[:,0]-A[:,0]))/dm
    cc=np.stack([ux,uy],1)
    r=np.linalg.norm(A-cc,axis=1)
    return cc,r,np.abs(d)>1e-11


def curvi_incircle(A,B,C,D,quad_pts):
    """circle tangent to lines AC, BD and internally tangent to unit circle, in wedge of arc AB.
    NOTE: A,B are wedge-target chord endpoints; lines always formed from these same args' diagonal pairs."""
    P=lineX(quad_pts[0],quad_pts[2],quad_pts[1],quad_pts[3])
    if P is None: return None
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        if n<1e-13: return None
        return np.array([a/n,b/n,c/n])
    Aq,Bq,Cq,Dq=quad_pts
    l1=lnform(Aq,Cq);l2=lnform(Bq,Dq)
    if l1 is None or l2 is None: return None
    if abs(l1[0]*l2[1]-l1[1]*l2[0])<1e-9: return None
    out=[]
    for sgn in (1,-1):
        bis=(l1-sgn*l2)
        if np.hypot(bis[0],bis[1])<1e-12: continue
        nrm=np.hypot(bis[0],bis[1])
        p0=np.array([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=np.array([-bis[1],bis[0]])/nrm
        # center c=p0+t d; radius = dist to l1 = |l1·[c,1]|; internal tangency: |c| = 1 - r (requires r<1)
        # solve |c|^2 = (1 - |g(t)|)^2 where g(t)=signed dist to l1 = g1 t + g0
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        # |c|^2 = t^2 + 2 (p0·d) t + |p0|^2
        pd=p0@d;p2=p0@p0
        # case r = +(g1 t+g0) or -(g1 t+g0): handle sign s2
        for s2 in (1,-1):
            # r = s2*(g1 t + g0) must be positive eventually
            # t^2 + 2 pd t + p2 = (1 - s2 g1 t - s2 g0)^2 = (s2 g1)^2 t^2 + 2 s2 g1 (s2 g0 -1) t + (s2 g0 -1)^2
            # hmm expand RHS: (1 - s2(g1 t+g0))^2 = 1 -2 s2 (g1 t+g0) + (g1 t+g0)^2
            qa=1-g1*g1
            qb=2*pd+2*s2*g1 # careful: expand properly below
            # LHS-RHS: t^2+2pd t+p2 -1 +2 s2(g1 t+g0) - (g1^2 t^2 + 2 g0 g1 t + g0^2)=0
            qa=1-g1*g1
            qb=2*pd+2*s2*g1-2*g0*g1
            qc2=p2-1+2*s2*g0-g0*g0
            if abs(qa)<1e-12:
                if abs(qb)<1e-12: continue
                rts=[-qc2/qb]
            else:
                disc=qb*qb-4*qa*qc2
                if disc<0: continue
                sq=np.sqrt(max(disc,0))
                rts=[(-qb+sq)/(2*qa),(-qb-sq)/(2*qa)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<1e-9 or r>2: continue
                if abs(np.linalg.norm(c)-(1-r))>1e-6: continue
                # touchpoints
                f1=foot(c,Aq,Cq);f2=foot(c,Bq,Dq)
                cn=np.linalg.norm(c)
                tom=c/cn if cn>1e-12 else None
                out.append({'center':c,'r':r,'tAC':f1,'tBD':f2,'tOm':tom,'bis':(sgn,s2),'t':t})
    if not out: return None
    # pick solution whose touchpoint on Omega is nearest to arc-midpoint of AB (the arc not containing C,D — approximate by midpoint of minor arc)
    abmid=(A+B)/2
    n=np.linalg.norm(abmid)
    if n<1e-9: return None
    abmid=abmid/n
    best=min(out,key=lambda s: np.linalg.norm(s['tOm']-abmid) if s['tOm'] is not None else 99)
    return best

def build5(A,B,C,D):
    V=build(A,B,C,D)
    for lbl,(x,y) in (('AB',(A,B)),('CD',(C,D)),('BC',(B,C)),('DA',(D,A))):
        s=curvi_incircle(x,y,C,D,(A,B,C,D)) if lbl in ('AB','CD') else curvi_incircle(x,y,A,D,(A,B,C,D))
        # simpler: curvi for wedge of chord xy: tangent lines are ALWAYS AC,BD
        s=curvi_incircle(x,y,C,D,(A,B,C,D))
        if s:
            V['cv'+lbl]=s['center']
            V['cv'+lbl+'r']=s['r']
            for kk in ('tAC','tBD','tOm'):
                if s[kk] is not None: V['cv'+lbl+kk]=s[kk]
    return V

t0=time.time()
