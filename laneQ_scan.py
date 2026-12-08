"""Lane Q: cevian E,F on non-Omega host circles + depth-3 Miquel + perpendicularity/tangency scan."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri

def centroid(A,B,C): return (A+B+C)/3
def ninepointc(A,B,C): return orthocenter(A,B,C)/2

def get_center(nm,A,B,C):
    if nm=='I': return incenter(A,B,C)
    if nm=='Ia': return excenter(A,B,C,'A')
    if nm=='H': return orthocenter(A,B,C)
    if nm=='O': return np.array([0.0,0.0])
    if nm=='G': return centroid(A,B,C)
    if nm=='K': return symmedian_pt(A,B,C)
    if nm=='N': return ninepointc(A,B,C)
    return None

def circle_second_line(P,Q,cc,r):
    """second intersection of line PQ with circle (cc,r), avoiding P if P on circle"""
    v=Q-P; aa=v@v
    if aa<1e-14: return None
    w=P-cc
    bb=2*w@v; cq=w@w-r*r
    disc=bb*bb-4*aa*cq
    if disc<0: return None
    sq=np.sqrt(disc)
    rts=[(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]
    # return the root farther from 0 (t=0 is P itself if P on circle)
    rts.sort(key=lambda t:abs(t),reverse=True)
    return P+rts[0]*v

def circle_second_circle(c1,r1,c2,r2,through):
    d=c2-c1; dd=d@d
    if dd<1e-14: return None
    a=(dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a*dd
    if h2<-1e-12: return None
    base=c1+a*d
    h=np.sqrt(max(h2,0))
    perp=np.array([-d[1],d[0]])/np.sqrt(dd)
    cands=[base+h*perp,base-h*perp]
    cands.sort(key=lambda z:np.linalg.norm(z-through),reverse=True)
    return cands[0]

def host_circle(nm,A,B,C):
    """returns (center,radius) of symmetric host circle."""
    if nm=='BHC':
        H=orthocenter(A,B,C)
        return circle3(B,H,C)
    if nm=='BIC':
        I=incenter(A,B,C)
        return circle3(B,I,C)
    if nm=='BIaC':
        Ia=excenter(A,B,C,'A')
        return circle3(B,Ia,C)
    if nm=='BOC':
        return circle3(B,np.array([0.0,0.0]),C)
    if nm=='w9':
        N=ninepointc(A,B,C)
        H=orthocenter(A,B,C)
        f=foot(H,B,C)
        if f is None: return (None,None)
        return N,np.linalg.norm(N-f)
    return (None,None)

def build_laneQ(A,B,C,Ppt,hostnm):
    cc,r=host_circle(hostnm,A,B,C)
    if cc is None or r is None: return None
    E=circle_second_line(B,Ppt,cc,r)
    F=circle_second_line(C,Ppt,cc,r)
    if E is None or F is None: return None
    p={'A':A,'B':B,'C':C,'P':Ppt,'E':E,'F':F}
    for nm in ['I','H','O','G','K','N','Ia']:
        x=get_center(nm,A,B,C)
        if x is not None: p[nm]=x
    # circles: (AEF),(PEF),(BEF),(CEF)
    chains={}
    for ring,nm in [((A,E,F),'AEF'),((Ppt,E,F),'PEF'),((B,E,F),'BEF'),((C,E,F),'CEF')]:
        c0,r0=circle3(*ring)
        if c0 is not None: chains[nm]=(c0,r0)
    # X = AP ∩ (AEF) second
    if 'AEF' in chains:
        c0,r0=chains['AEF']
        x=circle_second_line(A,Ppt,c0,r0)
        if x is not None: p['X']=x
    # depth-3 Miquel: (XBC)∩(XEF), (XBF)∩(XCE)
    if 'X' in p:
        X=p['X']
        cXBC,rXBC=circle3(X,B,C)
        cXEF,rXEF=circle3(X,E,F)
        if cXBC is not None and cXEF is not None:
            z=circle_second_circle(cXBC,rXBC,cXEF,rXEF,X)
            if z is not None and np.all(np.isfinite(z)): p['M1']=z
        cXBF,rXBF=circle3(X,B,F)
        cXCE,rXCE=circle3(X,C,E)
        if cXBF is not None and cXCE is not None:
            z=circle_second_circle(cXBF,rXBF,cXCE,rXCE,X)
            if z is not None and np.all(np.isfinite(z)): p['M2']=z
    # cross intersections
    for pair,nm in [((B,E,C,F),'Y'),((B,F,C,E),'Z'),((E,F,B,C),'W')]:
        z=lineX(*pair)
        if z is not None and np.all(np.isfinite(z)): p[nm]=z
    p['_chains']=chains
    return p

def flatten(p):
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<200}

def perturb_P(A,B,C,Pnm,t,off):
    P=get_center(Pnm,A,B,C)
    if P is None: return None
    v=P-A
    nrm=np.linalg.norm(v)
    if nrm<1e-12: return None
    vv=v/nrm
    n=np.array([-vv[1],vv[0]])
    return P+t*v+off*n

def scan(hostnm,Pnm,seed=5):
    rng=np.random.RandomState(seed)
    worlds=[];ctrls=[]
    tries=0
    while len(worlds)<10 and tries<400:
        tries+=1
        q=norm_tri(rng)
        A,B,C=q
        P=get_center(Pnm,A,B,C)
        if P is None: continue
        p=build_laneQ(A,B,C,P,hostnm)
        if p is None: continue
        f=flatten(p)
        if len(f)<8: continue
        Pc=perturb_P(A,B,C,Pnm,0.13,0.0)
        if Pc is None: continue
        pc=build_laneQ(A,B,C,Pc,hostnm)
        if pc is None: continue
        fc=flatten(pc)
        if len(fc)<8: continue
        worlds.append(f);ctrls.append(fc)
    print(hostnm,Pnm,'worlds:',len(worlds),flush=True)
    if len(worlds)<6: return
    p0=worlds[0]
    keys=sorted(p0)
    def symmetric_tuple_p(tup):
        def swap(k):
            m={'B':'C','C':'B','E':'F','F':'E'}
            return m.get(k,k)
        return tuple(sorted(swap(k) for k in tup))==tuple(sorted(tup))
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>200 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    dup=Pnm
    hits=[]
    # collinear triples
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if 'P' in tri and dup in tri: continue
        if 'Y' in tri and dup in tri: continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9:
                crs=[]
                for pc in ctrls:
                    if any(k not in pc for k in tri): break
                    crs.append(coll3(pc[tri[0]],pc[tri[1]],pc[tri[2]]))
                else:
                    cmx=max(crs)
                    if cmx>3e-3:
                        hits.append(('COLL*',mx,cmx,tri))
    # concyc quadruples
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple_p(qt): continue
        if 'P' in qt and dup in qt: continue
        if 'Y' in qt and dup in qt: continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8:
                crs=[]
                for pc in ctrls:
                    if any(k not in pc for k in qt): break
                    r=resn(pc,qt)
                    if r is None: break
                    crs.append(r)
                else:
                    cmx=max(crs)
                    if cmx>3e-3:
                        hits.append(('CONCYC*',mx,cmx,qt))
    print(hits if hits else '  no control-surviving hits',flush=True)
    for h in hits: print(h[0],'exact %.1e ctrl %.1e'%(h[1],h[2]),h[3],flush=True)
    # perpendicularity scan: angle 90 at middle point among symmetric triples involving E,F,X,M1,M2
    def perp(p,tri):
        x,y,z=[p[k] for k in tri]
        v1=x-y;v2=z-y
        n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
        if n1<1e-6 or n2<1e-6: return 9
        return abs(v1@v2)/(n1*n2)
    ph=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if 'P' in tri and dup in tri: continue
        if 'Y' in tri and dup in tri: continue
        r=perp(p0,tri)
        if r<3e-5:
            rs=[]
            for w in worlds:
                if any(k not in w for k in tri): break
                rs.append(perp(w,tri))
            else:
                if max(rs)<1e-9:
                    crs=[]
                    for pc in ctrls:
                        if any(k not in pc for k in tri): break
                        crs.append(perp(pc,tri))
                    else:
                        cmx=max(crs)
                        if cmx>3e-3:
                            ph.append((max(rs),cmx,tri))
    print('PERP survivors:',flush=True)
    for h in sorted(ph,key=lambda x:x[1])[:10]: print('PERP exact %.1e ctrl %.1e'%(h[0],h[1]),h[2],flush=True)

if __name__=='__main__':
    for host in ['BHC','BIC','BIaC','BOC','w9']:
        for Pnm in ['I','H','G','K','N','Ia']:
            try: scan(host,Pnm)
            except Exception as e: print(host,Pnm,'ERR',repr(e)[:100],flush=True)
