import numpy as np, re, sys
from filter_pipeline import *
from tangential_scan import lineX, circle3

txt=open('mined_fullcfg.txt').read()
blocks=txt.split('###')[1:]

def parse_block(b):
    lines=b.strip().split('\n')
    head=lines[0]
    m=re.match(r'rank ([\d.]+) (\w+): (.+)',head)
    if not m: return None
    rank=float(m.group(1));ty=m.group(2);stmt=m.group(3)
    cfg=[l.strip() for l in lines[1:] if '=' in l]
    return rank,ty,stmt,cfg

def resolve_point(tok,env):
    tok=tok.strip().strip('[]')
    return env.get(tok)

def test_concurrent(stmt,env,lines):
    # returns (holds_dev, concurrency_point) or None
    parts=[p.strip() for p in stmt.split(',')]
    # group as pairs of points: [A, B], [C, D], [E, F] or l
    grps=re.findall(r'\[(\w), (\w)\]|(l)',stmt)
    llines=[]
    for g in grps:
        if g[2]=='l':
            if 'l' in lines and lines['l'][0]=='pb':
                _,p1,p2=lines['l']
                # perpendicular bisector of p1p2: line through midpoint perp — represent as two points
                m1=(env[p1]+env[p2])/2
                v=env[p2]-env[p1]
                perp=np.array([-v[1],v[0]])
                llines.append((m1,m1+perp))
            else: return None
        else:
            a,b=g[0],g[1]
            if env.get(a) is None or env.get(b) is None: return None
            llines.append((env[a],env[b]))
    if len(llines)!=3: return None
    X=lineX(*llines[0],*llines[1])
    if X is None or not np.all(np.isfinite(X)): return None
    dev=coll3v(X,*llines[2])
    return dev,X

def test_concyc(stmt,env):
    pts=[p.strip() for p in stmt.split(',')]
    P=[env.get(p) for p in pts]
    if any(p is None for p in P): return None
    if len(P)!=4: return None
    c,r=circle3(P[0],P[1],P[2])
    if c is None: return None
    return abs(np.linalg.norm(P[3]-c)-r)/max(r,1e-9)

def test_collinear(stmt,env):
    pts=[p.strip() for p in stmt.split(',')]
    P=[env.get(p) for p in pts]
    if any(p is None for p in P): return None
    return coll3v(P[0],P[1],P[2])

def test_perp(stmt,env):
    grps=re.findall(r'\[(\w), (\w)\]',stmt)
    if len(grps)!=2: return None
    (a,b),(c,d)=grps
    if any(env.get(x) is None for x in (a,b,c,d)): return None
    v1=env[b]-env[a];v2=env[d]-env[c]
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-12 or n2<1e-12: return None
    return abs(np.dot(v1,v2))/n1/n2

def test_parallel(stmt,env):
    grps=re.findall(r'\[(\w), (\w)\]',stmt)
    if len(grps)!=2: return None
    (a,b),(c,d)=grps
    if any(env.get(x) is None for x in (a,b,c,d)): return None
    v1=env[b]-env[a];v2=env[d]-env[c]
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-12 or n2<1e-12: return None
    return abs(np.cross(v1,v2))/n1/n2

def test_equal(stmt,env):
    pts=[p.strip() for p in stmt.split(',')]
    if len(pts)!=4: return None
    P=[env.get(p) for p in pts]
    if any(p is None for p in P): return None
    d1=np.linalg.norm(P[0]-P[1]);d2=np.linalg.norm(P[2]-P[3])
    return abs(d1-d2)/max(d1,d2,1e-9)

testers={'ConcurrentLines':None,'ConcyclicPoints':test_concyc,'CollinearPoints':test_collinear,'PerpendicularLines':test_perp,'ParallelLines':test_parallel,'EqualLineSegments':test_equal}

rng=np.random.RandomState(101)
cycs=[]
while len(cycs)<5:
    q=cyclic_quad(rng)
    if q: cycs.append(q)
gens=[]
while len(gens)<4:
    q=general_quad(rng)
    if q: gens.append(q)

results=[]
for b in blocks:
    pb=parse_block(b)
    if not pb: continue
    rank,ty,stmt,cfg=pb
    # verify on cyclic
    devs=[];pts=[]
    badc=False
    for q in cycs:
        env,lines=build_env(cfg,*q)
        if ty=='ConcurrentLines':
            r=test_concurrent(stmt,env,lines)
            if r is None: badc=True;break
            devs.append(r[0]);pts.append((env,r[1]))
        else:
            t=testers.get(ty)
            if t is None: badc=True;break
            d=t(stmt,env)
            if d is None: badc=True;break
            devs.append(d)
    if badc or not devs: continue
    vc=max(devs)
    if vc>1e-9: continue  # doesn't even verify
    # FILTER 1: non-cyclic kill — does it hold on general quads?
    devg=[]
    for q in gens:
        env,lines=build_env(cfg,*q)
        try:
            if ty=='ConcurrentLines':
                r=test_concurrent(stmt,env,lines)
                devg.append(r[0] if r else 1.0)
            else:
                t=testers.get(ty);d=t(stmt,env) if t else None
                devg.append(d if d is not None else 1.0)
        except Exception:
            devg.append(1.0)
    ncyc=(max(devg)<1e-9) if devg else False

    # FILTER 4: constructed-point collapse — any constructed point coinciding with O/P/E/F/circumradius-trivial probes
    collapse=[]
    if pts or True:
        q0=cycs[0]
        env0,_l=build_env(cfg,*q0)
        A,B,C,D=q0
        probes={}
        c0,r0=circle3(A,B,C)
        probes['O']=c0
        # arc midpoints
        for nm,(u,v) in [('mAB',(A,B)),('mBC',(B,C)),('mCD',(C,D)),('mDA',(D,A))]:
            mid=(u+v)/2
            vv=mid-c0;nn=np.linalg.norm(vv)
            if nn>1e-9:
                for sgn in (1,-1):
                    probes[nm+('+' if sgn>0 else '-')]=c0+sgn*vv/nn*r0
        Pp=lineX(A,C,B,D)
        if Pp is not None:
            for nm,tri in [('iPAB',(Pp,A,B)),('iPBC',(Pp,B,C)),('iPCD',(Pp,C,D)),('iPDA',(Pp,D,A))]:
                try: probes[nm]=incenter(*tri)
                except Exception: pass
        for nm,val in env0.items():
            if nm in 'ABCD' or val is None or not isinstance(val,np.ndarray): continue
            for pn,pv in probes.items():
                if pv is not None and np.linalg.norm(val-pv)<1e-8:
                    collapse.append(f'{nm}={pn}')

    # FILTER 2/3 for concurrencies: concurrency point coincidence
    coincide=[]
    if ty=='ConcurrentLines' and pts:
        env,X=pts[0]
        A,B,C,D=env['A'],env['B'],env['C'],env['D']
        probes={}
        probes['P']=lineX(A,C,B,D)
        c0,r0=circle3(A,B,C)
        probes['O']=c0
        E0=lineX(A,B,C,D);F0=lineX(B,C,D,A)
        probes['E']=E0;probes['F']=F0
        # arc midpoints on circumcircle
        for nm,(u,v) in [('mAB',(A,B)),('mBC',(B,C)),('mCD',(C,D)),('mDA',(D,A))]:
            mid=(u+v)/2
            vv=mid-c0;n=np.linalg.norm(vv)
            if n>1e-9:
                for sgn in (1,-1):
                    cand=c0+sgn*vv/n*r0
                    probes[nm+('+' if sgn>0 else '-')]=cand
        # incenters of P-triangles
        Pp=probes['P']
        if Pp is not None:
            for nm,tri in [('iPAB',(Pp,A,B)),('iPBC',(Pp,B,C)),('iPCD',(Pp,C,D)),('iPDA',(Pp,D,A))]:
                try: probes[nm]=incenter(*tri)
                except Exception: pass
        for nm,pt in probes.items():
            if pt is not None and np.linalg.norm(X-pt)<1e-8:
                coincide.append(nm)
    results.append(dict(rank=float(rank),ty=ty,stmt=stmt,cfg=';'.join(cfg)[:200],verify=float(vc),noncyclic=bool(ncyc),coincide=list(coincide)+list(collapse)))

print('verified theorems:',len(results))
nc_kills=sum(1 for r in results if r['noncyclic'])
co_kills=sum(1 for r in results if r['coincide'])
print('filter1 noncyclic kills:',nc_kills)
print('filter2/3 coincidence kills:',co_kills)
surv=[r for r in results if not r['noncyclic'] and not r['coincide']]
print('SURVIVORS:',len(surv))
surv.sort(key=lambda r:-r['rank'])
import json
json.dump(results,open('filter_results.json','w'),indent=1)
for r in surv[:15]:
    print(f"  rank{r['rank']:.0f} [{r['ty']}] {r['stmt'][:90]}")
