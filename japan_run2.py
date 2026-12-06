import numpy as np, itertools
from japan_scan import rand_cyclic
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
rng=np.random.RandomState(7)
quads=[]
while len(quads)<8:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
centers=['IA','IB','IC','ID','HA','HB','HC','HD']
hubs=['E','F','P','O']  # Q excluded from hubs-as-construction since artifact-prone; Q only as TARGET
alln=centers+hubs
out=open('japan_hits2.txt','w')
# concyc scan: X from lines among alln (NOT involving Q), target circle includes Q + pair not trivially collinear
lines=list(itertools.combinations(alln,2))
pairs=list(itertools.combinations(alln,2))
cnt=0
tested=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for pr in pairs:
        tested+=1
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=concyc4(X,s[pr[0]],s[pr[1]],s['Q'])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'XCQ {l1} x {l2} concyc {pr},Q {mx:.1e}\n');out.flush()
            cnt+=1
print('tested',tested,'hits',cnt,flush=True)
# non-Q concyc: X concyc with TRIPLES among alln (mixing worlds) — catches non-Q couplings
cnt2=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for tri in itertools.combinations(alln,3):
        if len(set(tri)&set(centers))==0 or len(set(tri)&set(hubs))==0: continue
        ok=True;mx=0
        for s in quads[:5]:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=concyc4(X,s[tri[0]],s[tri[1]],s[tri[2]])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            # confirm on remaining quads
            mx2=0;ok2=True
            for s in quads[5:]:
                X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
                if X is None or not np.all(np.isfinite(X)): ok2=False;break
                mx2=max(mx2,concyc4(X,s[tri[0]],s[tri[1]],s[tri[2]]))
            if ok2 and mx2<1e-10:
                out.write(f'XCT {l1} x {l2} concyc {tri} {max(mx,mx2):.1e}\n');out.flush()
                cnt2+=1
print('non-Q concyc hits',cnt2,flush=True)
# collinear: X coll pairs, construction lines not through Q
cnt3=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for pr in pairs:
        if set(pr)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads[:5]:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=coll3v(X,s[pr[0]],s[pr[1]])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            mx2=0;ok2=True
            for s in quads[5:]:
                X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
                if X is None or not np.all(np.isfinite(X)): ok2=False;break
                mx2=max(mx2,coll3v(X,s[pr[0]],s[pr[1]]))
            if ok2 and mx2<1e-10:
                out.write(f'XCL {l1} x {l2} coll {pr} {max(mx,mx2):.1e}\n');out.flush()
                cnt3+=1
print('X-coll hits',cnt3,flush=True)
out.close()
