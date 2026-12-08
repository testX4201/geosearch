"""Lane R: non-degenerate w9 host + symmetric circle pairs, with coincidence filtering, PERP/concurrency focus."""
import numpy as np
from itertools import combinations
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri
from laneQ_scan import host_circle, circle_second_line, circle_second_circle, flatten, build_laneQ, perturb_P, get_center

def centroid(A,B,C): return (A+B+C)/3

def build_circlepair(A,B,C,Ppt):
    """E = (ABP)∩AC second, F = (ACP)∩AB second — symmetric circle pair construction."""
    cABP,rABP=circle3(A,B,Ppt)
    cACP,rACP=circle3(A,C,Ppt)
    if cABP is None or cACP is None: return None
    E=circle_second_line(A,C,cABP,rABP)
    F=circle_second_line(A,B,cACP,rACP)
    if E is None or F is None: return None
    p={'A':A,'B':B,'C':C,'P':Ppt,'E':E,'F':F}
    for nm in ['I','H','O','G','K','N','Ia']:
        x=get_center(nm,A,B,C)
        if x is not None: p[nm]=x
    chains={}
    for ring,nm in [((A,E,F),'AEF'),((Ppt,E,F),'PEF'),((B,E,F),'BEF'),((C,E,F),'CEF')]:
        c0,r0=circle3(*ring)
        if c0 is not None: chains[nm]=(c0,r0)
    if 'AEF' in chains:
        c0,r0=chains['AEF']
        x=circle_second_line(A,Ppt,c0,r0)
        if x is not None: p['X']=x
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
    for pair,nm in [((B,F,C,E),'Z'),((E,F,B,C),'W')]:
        z=lineX(*pair)
        if z is not None and np.all(np.isfinite(z)): p[nm]=z
    return flatten(p)

def coincidence_flags(f):
    """detect any pair of pool points closer than 1e-9 — degenerate construction."""
    keys=sorted(f)
    bad=[]
    for i,x in enumerate(keys):
        for y in keys[i+1:]:
            if np.linalg.norm(f[x]-f[y])<1e-9:
                bad.append((x,y))
    return bad

def scan_mode(builder,hostnm,Pnm,seed=5):
    rng=np.random.RandomState(seed)
    worlds=[];ctrls=[]
    tries=0
    while len(worlds)<10 and tries<400:
        tries+=1
        q=norm_tri(rng)
        A,B,C=q
        P=get_center(Pnm,A,B,C)
        if P is None: continue
        if builder=='host':
            pp=build_laneQ(A,B,C,P,hostnm)
            f=flatten(pp) if pp else None
        else:
            f=build_circlepair(A,B,C,P)
        if f is None or len(f)<8 or 'M1' not in f: continue
        bad=coincidence_flags({k:v for k,v in f.items() if k in ('A','B','C','E','F','X','Z','W','M1','M2','P')})
        if bad: continue
        Pc=perturb_P(A,B,C,Pnm,0.13,0.0)
        if Pc is None: continue
        if builder=='host':
            pc=build_laneQ(A,B,C,Pc,hostnm)
            fc=flatten(pc) if pc else None
        else:
            fc=build_circlepair(A,B,C,Pc)
        if fc is None or len(fc)<8 or 'M1' not in fc: continue
        worlds.append(f);ctrls.append(fc)
    print(builder,hostnm,Pnm,'worlds:',len(worlds),flush=True)
    if len(worlds)<6: return
    p0=worlds[0]
    keys=sorted(p0)
    dup=Pnm
    def symmetric_tuple_p(tup):
        def swap(k):
            m={'B':'C','C':'B','E':'F','F':'E'}
            return m.get(k,k)
        return tuple(sorted(swap(k) for k in tup))==tuple(sorted(tup))
    def ok(tup):
        if not symmetric_tuple_p(tup): return False
        if 'P' in tup and dup in tup: return False
        if 'Y' in tup and dup in tup: return False
        if 'Y' in tup and 'P' in tup: return False
        return True
    def perp(p,tri):
        x,y,z=[p[k] for k in tri]
        v1=x-y;v2=z-y
        n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
        if n1<1e-9 or n2<1e-9: return 9.0
        return abs(v1@v2)/(n1*n2)
    # PERP scan
    ph=[]
    for tri in combinations(keys,3):
        if not ok(tri): continue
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
                        if cmx>3e-3: ph.append((max(rs),cmx,tri))
    # COLL scan
    ch=[]
    for tri in combinations(keys,3):
        if not ok(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5:
            rs=[]
            for w in worlds:
                if any(k not in w for k in tri): break
                rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
            else:
                if max(rs)<1e-9:
                    crs=[]
                    for pc in ctrls:
                        if any(k not in pc for k in tri): break
                        crs.append(coll3(pc[tri[0]],pc[tri[1]],pc[tri[2]]))
                    else:
                        cmx=max(crs)
                        if cmx>3e-3: ch.append((max(rs),cmx,tri))
    for lbl,hh in [('PERP',ph),('COLL',ch)]:
        for h in sorted(hh,key=lambda x:-x[1])[:8]: print(lbl,'exact %.1e ctrl %.2e'%(h[0],h[1]),h[2],flush=True)
    if not ph and not ch: print('  none',flush=True)

if __name__=='__main__':
    for Pnm in ['I','K','Ia','G']:
        try: scan_mode('host','w9',Pnm)
        except Exception as e: print('w9',Pnm,'ERR',repr(e)[:100],flush=True)
