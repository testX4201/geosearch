# final deep scan: bicentric quads, depth-2 points (intersections of inverse-lines, tangent intersections, second-generation), all incidence shapes
import numpy as np
from itertools import combinations
from bicentric_scan import build_bicentric
from tangential_scan import lineX, circle3
import sys
rng=np.random.RandomState(5)
quads=[]
while len(quads)<8:
    g1=rng.uniform(0.5,2.2);g2=rng.uniform(0.5,2.2)
    if abs(g1-g2)<0.15: continue
    r=build_bicentric(g1,g2,base=rng.uniform(0,6))
    if r is None: continue
    if any(np.linalg.norm(r[k])>1e3 for k in 'ABCDEFPQ'): continue
    quads.append(r)
def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2
def concyc4(p1,p2,p3,p4):
    c,r=circle3(p1,p2,p3)
    if c is None: return 1.0
    return abs(np.linalg.norm(p4-c)-r)/max(r,1e-9)
names=['A','B','C','D','E','F','P','Q','I','O','K','L','M','N']
s0=quads[0]
pairs=list(combinations(names,2))
lines=[]
for pr in pairs:
    P1,P2=s0[pr[0]],s0[pr[1]]
    if np.linalg.norm(P2-P1)<1e-8: continue
    found=False
    for rep in lines:
        r1,r2=s0[rep[0]],s0[rep[1]]
        if coll3v(r1,r2,P1)<1e-7 and coll3v(r1,r2,P2)<1e-7:
            found=True;break
    if not found: lines.append(pr)
def depth1(s):
    pts={}
    for i,l1 in enumerate(lines):
        for l2 in lines[i+1:]:
            if set(l1)&set(l2): continue
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is not None and np.all(np.isfinite(X)) and np.linalg.norm(X)<1e4:
                pts[(l1,l2)]=X
    return pts
print('building depth1...',flush=True)
d1=[depth1(s) for s in quads]
keys=set(d1[0].keys())
for d in d1[1:]: keys&=set(d.keys())
keys=sorted(keys)
print('depth1 pts:',len(keys),flush=True)
# depth1 points on CIRCLES through seed pairs: concyc scan X + 3 seeds
hits=[]
for ki,k in enumerate(keys):
    X0=d1[0][k]
    coinc=False
    for nm in names:
        if np.linalg.norm(X0-s0[nm])<1e-6: coinc=True;break
    if coinc: continue
    for tri in combinations(names,3):
        devs=[]
        for qi in range(len(quads)):
            s=quads[qi]
            devs.append(concyc4(d1[qi][k],s[tri[0]],s[tri[1]],s[tri[2]]))
        if max(devs)<1e-7:
            hits.append((k,tri,max(devs)))
    pass
print('depth1 concyc hits:',len(hits))
seen=set()
for h in hits:
    key=(str(sorted(h[0][0])),str(sorted(h[0][1])),h[1])
    print('  X(',h[0][0],'x',h[0][1],') concyc',h[1],f'{h[2]:.0e}')
