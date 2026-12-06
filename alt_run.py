import numpy as np, itertools, sys
from alt_lane_scan import build_alt, incenter
from tangential_scan import lineX, circle3
def concyc4(p1,p2,p3,p4):
    c,r=circle3(p1,p2,p3)
    if c is None: return 1.0
    return abs(np.linalg.norm(p4-c)-r)/max(r,1e-9)
def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2
rng=np.random.RandomState(0)
quads=[]
tries=0
while len(quads)<6 and tries<3000:
    tries+=1
    pts=rng.rand(4,2)*4
    def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    cs=[cross(pts[i],pts[(i+1)%4],pts[(i+2)%4]) for i in range(4)]
    if not(all(x>0 for x in cs) or all(x<0 for x in cs)): continue
    r=build_alt(pts)
    if r is None: continue
    if any(np.linalg.norm(r[k])>1e2 for k in 'EFPQ'): continue
    quads.append(r)
print('quads:',len(quads),flush=True)
names=['E','F','P','Q','I1','I2','I3','I4']
# collinear triples among the 8 centers
hits=[]
for t in itertools.combinations(names,3):
    devs=[coll3v(s[t[0]],s[t[1]],s[t[2]]) for s in quads]
    if max(devs)<1e-9: hits.append(('coll',t,max(devs)))
# concyc quadruples
for t in itertools.combinations(names,4):
    devs=[concyc4(s[t[0]],s[t[1]],s[t[2]],s[t[3]]) for s in quads]
    if max(devs)<1e-9: hits.append(('concyc',t,max(devs)))
print('seed-level hits:',len(hits))
for h in hits: print(' ',h)
# depth-1: intersections of center-lines concyc with pairs
lines=list(itertools.combinations(names,2))
pairs=list(itertools.combinations(names,2))
cnt=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for pr in pairs:
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)): ok=False;break
            dv=concyc4(X,s[pr[0]],s[pr[1]],s['Q'])
            mx=max(mx,dv)
            if mx>1e-9: ok=False;break
        if ok:
            hits.append(('X-concyc-Q',l1,l2,pr,mx))
            print(' X(',l1,'x',l2,') concyc Q,',pr,mx,flush=True)
            cnt+=1
print('X-concyc hits with Q:',cnt)
