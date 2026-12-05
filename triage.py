# automated kill-screen for mixed scan hits
import sys
src=open('mixed_scan5.py').read()
exec(src.split('random.seed')[0])

def get_x(pts,cfix,cxx):
    resid=make_resid2(pts,cfix,cxx)
    xi=[x for x in solve_sys(pts,resid) if inside(x,pts)]
    return xi[0] if len(xi)==1 else None

def screen(cfix,cxx,concl):
    # returns list of kill reasons or ['SURVIVES-SCREEN']
    kills=[]
    insts=[]
    for seed in range(300,330):
        pts=gen_cyc(1,seed)[0]
        X=get_x(pts,cfix,cxx)
        if X is not None: insts.append((pts,X))
    if len(insts)<3: return ['TOO-RARE-existence(%d/30)'%len(insts)]
    A,B,C,D=insts[0][0]
    # 1. tangent readings: any circle through 2 vertices + X tangent to a side/diagonal line at a vertex?
    import itertools
    def deg(r): return r*180/np.pi
    tcount=0
    for pts,X in insts:
        hit1=False
        for v1,v2 in itertools.combinations(range(4),2):
            try: cc=circumcenter(pts[v1],pts[v2],X)
            except Exception: continue
            for vt in range(4):
                for lo in range(4):
                    if lo==vt: continue
                    P = pts[vt] if vt in (v1,v2) else (X if vt==99 else None)
            # test tangency at each of v1,v2,X on circle vs lines to other vertices
            for tp,tpname in [(pts[v1],'v'),(pts[v2],'v'),(X,'X')]:
                rad=tp-cc
                tang=np.array([-rad[1],rad[0]])
                for l1,l2 in itertools.combinations(range(4),2):
                    ld=pts[l2]-pts[l1]
                    if np.linalg.norm(ld)<1e-9: continue
                    if abs(np.dot(tang,ld)/np.linalg.norm(tang)/np.linalg.norm(ld))>1-1e-8:
                        hit1=True
        if hit1: tcount+=1
    if tcount==len(insts):
        kills.append('TANGENT-READING universal')
    # 2. X coincides with known centers: diagonal intersection, circumcenter foot etc
    dk=0
    for pts,X in insts:
        dg=lineX(pts[0],pts[2],pts[1],pts[3])
        if dg is not None and np.linalg.norm(X-dg)<1e-8: dk+=1
    if dk==len(insts): kills.append('X=diag-intersection')
    # 3. similarity kill for arcmid conclusions already in scan; here check X-pair triangles similar to vertex triangles
    return kills or ['SURVIVES-SCREEN n=%d'%len(insts)]

import ast as _ast
seen=set()
for fn in ['mixed_hits4.log','mixed_hits5.log','mixed_hits3.log']:
    try: lines=open(fn).read().strip().split('\n')
    except: continue
    for ln in lines:
        if not ln.startswith('MIXED'): continue
        parts=ln.split(' ',1)
        try:
            payload=ln[6:]
            # parse tuples with ast
            import re
            m=re.match(r"(\(.*?\)) (\(.*?\)) (\(.*?\))\s*$", payload)
            if not m: continue
            cfix=eval(m.group(1));cxx=eval(m.group(2));concl=eval(m.group(3))
        except Exception as e: continue
        key=(str(cfix),str(cxx),str(concl))
        if key in seen: continue
        seen.add(key)
        print(key, screen(cfix,cxx,concl))
