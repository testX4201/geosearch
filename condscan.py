# CONDITIONED-PROBLEM SCANNER
# Scan (condition, conclusion) pairs: Newton-solve quads with condition exact,
# then check whether conclusion is uniformly machine-zero across independent solutions.
# A hit = candidate conditional problem "if condition then conclusion".
exec(open("inversion.py").read().split("if False")[0])
import numpy as np

def mkquad(ts):
    return [np.array([np.cos(t),np.sin(t)]) for t in ts]

def objs(pts):
    A,B,C,D=pts
    d={}
    d['E']=lineX(A,B,C,D)   # AB∩CD
    d['F']=lineX(A,D,B,C)   # AD∩BC
    d['G']=lineX(A,C,B,D)   # AC∩BD
    d['MA']=(B+C)/2  # midpoints of sides
    d['MB']=(C+D)/2
    d['MC']=(D+A)/2
    d['MD']=(A+B)/2
    d['N1']=(A+C)/2  # diagonal midpoints
    d['N2']=(B+D)/2
    d['O']=np.zeros(2)
    return d

def ang(p1,v,p2):
    a=np.arctan2(np.cross(p1-v,p2-v),np.dot(p1-v,p2-v))
    return a

def conditions(pts,d):
    A,B,C,D=pts
    E,F,G=d['E'],d['F'],d['G']
    out={}
    if E is not None and F is not None:
        out['par:EF||AC']=np.cross(F-E,C-A)
        out['par:EF||BD']=np.cross(F-E,D-B)
    if d['N1'] is not None:
        out['par:N1N2||AB']=np.cross(d['N2']-d['N1'],B-A)
        out['par:N1N2||CD']=np.cross(d['N2']-d['N1'],D-C)
    # angle equalities
    out['ang:BAC=CAD']=ang(B,A,C)-ang(C,A,D)
    out['ang:ABD=DBC']=ang(A,B,D)-ang(D,B,C)
    # metric
    la,lb,lc,ld=np.linalg.norm(B-A),np.linalg.norm(C-B),np.linalg.norm(D-C),np.linalg.norm(A-D)
    out['m:AB+CD=BC+DA']=la+lc-lb-ld   # tangential condition
    out['m:AB*CD=BC*DA']=la*lc-lb*ld   # harmonic condition
    if G is not None:
        out['m:OG=0']=np.linalg.norm(G)  # concurrent diagonals at center — degenerate sense
    return out

def conclusions(pts,d):
    A,B,C,D=pts
    E,F,G=d['E'],d['F'],d['G']
    out={}
    if E is not None and F is not None and G is not None:
        # Newton-Gauss: midpoints of EF,EG... collinearity of diagonal midpoints with stuff
        out['col:N1N2-midEF']=coldev(d['N1'],d['N2'],(E+F)/2)
    if E is not None:
        out['col:O,E,N1']=coldev(np.zeros(2),E,d['N1'])
        out['col:O,E,N2']=coldev(np.zeros(2),E,d['N2'])
    if F is not None:
        out['col:O,F,N1']=coldev(np.zeros(2),F,d['N1'])
    if E is not None and F is not None:
        # perpendicularity EF perp OG
        out['perp:EF_OG']=np.dot(F-E,G-np.zeros(2))/(np.linalg.norm(F-E)*max(np.linalg.norm(G),1e-9))
    return out

def solve_cond(ts0,cfun,tol=1e-12,maxit=90):
    ts=ts0.copy()
    for it in range(maxit):
        pts=mkquad(ts)
        d=objs(pts)
        v=cfun(pts,d)
        if v is None or not np.isfinite(v): return None
        if abs(v)<tol: return ts
        h=1e-6;J=[]
        for i in [1,2,3]:
            t2=ts.copy();t2[i]+=h
            p2=mkquad(t2);d2=objs(p2)
            v2=cfun(p2,d2)
            if v2 is None or not np.isfinite(v2): return None
            J.append((v2-v)/h)
        J=np.array(J)
        if np.linalg.norm(J)<1e-11: return None
        dt=np.linalg.lstsq(np.atleast_2d(J),np.array([-v]),rcond=None)[0]
        if np.max(np.abs(dt))>1.2: return None
        for k,i in enumerate([1,2,3]): ts[i]+=dt[k]
    return None

def scan_pair(cname,kfun,conclfun,nseed=60):
    hits=[]
    ntested=0
    for seed in range(500,500+nseed):
        rng=np.random.RandomState(seed)
        ts=np.sort(np.concatenate([[0.0],rng.rand(3)*5.5+0.2]))
        if np.min(np.diff(np.concatenate([ts,[ts[0]+2*np.pi]])))<0.2: continue
        ts2=solve_cond(ts,lambda p,d: kfun(p,d)[cname] if cname in kfun(p,d) else None)
        if ts2 is None: continue
        ts2s=np.sort(ts2)
        if np.min(np.diff(np.concatenate([ts2s,[ts2s[0]+2*np.pi]])))<0.15: continue
        pts=mkquad(ts2s)
        d=objs(pts)
        cs=conclfun(pts,d)
        ntested+=1
        for cn,v in cs.items():
            if v is not None and np.isfinite(v) and abs(v)<1e-8:
                hits.append((cn,seed,abs(v)))
    return hits,ntested


def uncond_devs(nq=40):
    # measure each conclusion dev in random unconditioned quads
    acc={}
    for seed in range(900,900+nq):
        pts=mkquad(np.sort(np.concatenate([[0.0],np.random.RandomState(seed).rand(3)*5.5+0.2])))
        d=objs(pts)
        for cn,v in conclusions(pts,d).items():
            if v is not None and np.isfinite(v):
                acc.setdefault(cn,[]).append(abs(v))
    return {cn:min(vs) for cn,vs in acc.items()}

def scan2(nseed=120):
    ud=uncond_devs()
    print('unconditional min-devs (large = condition-dependent candidate conclusions):')
    for cn,v in ud.items(): print('  ',cn,'%.3f'%v)
    print()
    results={}
    for cname in ['m:AB*CD=BC*DA','m:AB+CD=BC+DA','ang:BAC=CAD','ang:ABD=DBC','par:EF||AC','par:EF||BD']:
        hits=[]
        nt=0
        for seed in range(1100,1100+nseed):
            rng=np.random.RandomState(seed)
            ts=np.sort(np.concatenate([[0.0],rng.rand(3)*5.5+0.2]))
            if np.min(np.diff(np.concatenate([ts,[ts[0]+2*np.pi]])))<0.2: continue
            def cf(p,d,cn=cname):
                cs=conditions(p,d)
                return cs[cn] if cn in cs else None
            ts2=solve_cond(ts,cf)
            if ts2 is None: continue
            ts2s=np.sort(np.mod(ts2,2*np.pi))
            if np.min(np.diff(np.concatenate([ts2s,[ts2s[0]+2*np.pi]])))<0.15: continue
            pts=mkquad(ts2s)
            d=objs(pts)
            nt+=1
            for cn,v in conclusions(pts,d).items():
                if v is not None and np.isfinite(v) and abs(v)<1e-8 and ud.get(cn,9)>0.01:
                    hits.append((cn,seed))
        from collections import Counter
        cnt=Counter(h[0] for h in hits)
        strong={k:v for k,v in cnt.items() if v>nt*0.8 and nt>5}
        print(cname,'tested',nt,'COND-DEP hits:',dict(cnt),'STRONG:',strong)
        results[cname]=strong
    return results

if __name__=='__main__' and False:
    pass

if __name__=='__main__':
    scan2()
