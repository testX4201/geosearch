"""Lane P: cevian/pedal mirror-pair circle chains, strictly B-C-symmetric."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri

def centroid(A,B,C): return (A+B+C)/3
def ninepointc(A,B,C):
    H=orthocenter(A,B,C)
    return H/2

def second_inter(P,Q):
    if P is None or Q is None: return None
    v=Q-P; aa=v@v
    if aa<1e-14: return None
    bb=2*P@v;cc=P@P-1
    disc=bb*bb-4*aa*cc
    if disc<0: return None
    sq=np.sqrt(disc)
    r1,r2=(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)
    for t in (r1,r2):
        if abs(t)>1e-8: return P+t*v
    return P+r1*v

def get_center(nm,A,B,C):
    if nm=='I': return incenter(A,B,C)
    if nm=='Ia': return excenter(A,B,C,'A')
    if nm=='H': return orthocenter(A,B,C)
    if nm=='O': return np.array([0.0,0.0])
    if nm=='G': return centroid(A,B,C)
    if nm=='K': return symmedian_pt(A,B,C)
    if nm=='N': return ninepointc(A,B,C)
    return None

def build_with_P(A,B,C,Ppt,driver_mode):
    p={'A':A,'B':B,'C':C,'P':Ppt}
    if driver_mode=='cevian_sides':
        E=lineX(B,Ppt,A,C);F=lineX(C,Ppt,A,B)
    elif driver_mode=='pedal':
        E=foot(Ppt,A,C);F=foot(Ppt,A,B)
    elif driver_mode=='cevian_omega':
        E=second_inter(Ppt,B);F=second_inter(Ppt,C)
    else: return None
    if E is None or F is None: return None
    p['E']=E;p['F']=F
    for nm in ['I','H','O','G','K','N','Ia']:
        x=get_center(nm,A,B,C)
        if x is not None: p[nm]=x
    chains={}
    for ring,nm in [((A,E,F),'AEF'),((Ppt,E,F),'PEF'),((B,E,F),'BEF'),((C,E,F),'CEF')]:
        cc,r=circle3(*ring)
        if cc is not None: chains[nm]=(cc,r)
    if 'AEF' in chains:
        cc,r=chains['AEF']
        v=Ppt-A;aa=v@v
        if aa>1e-14:
            w=A-cc;bb=2*w@v;cq=w@w-r*r
            disc=bb*bb-4*aa*cq
            if disc>=0:
                sq=np.sqrt(disc)
                for t in [(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]:
                    if abs(t)>1e-8:
                        p['X']=A+t*v;break
    for pair,nm in [((B,E,C,F),'Y'),((B,F,C,E),'Z'),((E,F,B,C),'W')]:
        z=lineX(*pair)
        if z is not None and np.all(np.isfinite(z)): p[nm]=z

    # depth-2: second intersections of chain circles with each other (Miquel-type)
    ckeys=list(chains)
    def circle_second(c1,r1,c2,r2,through):
        # second intersection of circles passing through common point 'through'
        # radical axis: line through intersections; compute via algebra
        d=c2-c1
        dd=d@d
        if dd<1e-14: return None
        a=(dd+r1*r1-r2*r2)/(2*dd)
        h2=r1*r1-a*a*dd
        base=c1+a*d
        if h2<0: return None
        h=np.sqrt(max(h2,0))
        perp=np.array([-d[1],d[0]])/np.sqrt(dd)
        for s in (1,-1):
            cand=base+s*h*perp
            if np.linalg.norm(cand-through)>1e-6:
                return cand
        return base+h*perp
    for i in range(len(ckeys)):
        for j in range(i+1,len(ckeys)):
            n1,n2=ckeys[i],ckeys[j]
            c1,r1=chains[n1];c2,r2=chains[n2]
            # common points: iterate pool candidates
            commons={'AEFBEF':B,'AEFCEF':C,'AEFPEF':E,'BEFCEF':E,'BEFPEF':E,'CEFPEF':E}
            # find shared pool point on both circles
            shared=None
            for k in ('A','B','C','E','F','P'):
                if k in (n1,n2): pass
            # simpler: check E,F,B,C,A membership in ring names
            for pt in ('A','B','C','E','F','P'):
                if pt in n1 and pt in n2:
                    # crude: if the point name appears in both circle names as a letter position-wise it's in both rings
                    shared={'A':A,'B':B,'C':C,'E':E,'F':F,'P':Ppt}[pt]
                    break
            if shared is not None:
                z=circle_second(c1,r1,c2,r2,shared)
                if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<100:
                    p['m'+n1[:2]+n2[:2]]=z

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

def scan_mode(Pnm,mode,seed=5,budget_pairs=12):
    rng=np.random.RandomState(seed)
    worlds=[];ctrls=[]
    tries=0
    while len(worlds)<budget_pairs and tries<400:
        tries+=1
        q=norm_tri(rng)
        A,B,C=q
        P=get_center(Pnm,A,B,C)
        if P is None: continue
        p=build_with_P(A,B,C,P,mode)
        if p is None or len(p)<8: continue
        Pc=perturb_P(A,B,C,Pnm,0.13,0.0)
        if Pc is None: continue
        pc=build_with_P(A,B,C,Pc,mode)
        if pc is None or len(pc)<8: continue
        worlds.append((A,B,C,p));ctrls.append(pc)
    print(Pnm,mode,'worlds:',len(worlds),flush=True)
    if len(worlds)<6: return
    p0=worlds[0][3]
    keys=sorted(p0)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>200 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    def symmetric_tuple_p(tup):
        def swap(k):
            m={'B':'C','C':'B','E':'F','F':'E'}
            return m.get(k,k)
        return tuple(sorted(swap(k) for k in tup))==tuple(sorted(tup))
    out=[];outc=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    dup=Pnm
    cands=[t for t in cands if not ('P' in t and dup in t)]
    for tri in cands:
        rs=[]
        for (A,B,C,p) in worlds:
            if any(k not in p for k in tri): break
            rs.append(coll3(p[tri[0]],p[tri[1]],p[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9:
                crs=[]
                for pc in ctrls:
                    if any(k not in pc for k in tri): break
                    crs.append(coll3(pc[tri[0]],pc[tri[1]],pc[tri[2]]))
                else:
                    cmx=max(crs)
                    out.append(('COLL',mx,cmx,tri))
    print('COLL survivors (exact, ctrl-resid):',flush=True)
    for h in sorted(out,key=lambda x:x[2])[:20]: print(h[0],'exact %.1e ctrl %.1e'%(h[1],h[2]),h[3],flush=True)
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple_p(qt): continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    cands4=[t for t in cands4 if not ('P' in t and dup in t)]
    for qt in cands4:
        rs=[]
        for (A,B,C,p) in worlds:
            if any(k not in p for k in qt): break
            r=resn(p,qt)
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
                    outc.append(('CONCYC',mx,cmx,qt))
    print('CONCYC survivors (exact, ctrl-resid):',flush=True)
    for h in sorted(outc,key=lambda x:x[2])[:20]: print(h[0],'exact %.1e ctrl %.1e'%(h[1],h[2]),h[3],flush=True)

if __name__=='__main__':
    for mode in ['cevian_sides','pedal','cevian_omega']:
        for Pnm in ['I','H','G','K','N','Ia']:
            try: scan_mode(Pnm,mode)
            except Exception as e: print(Pnm,mode,'ERR',repr(e)[:120],flush=True)
