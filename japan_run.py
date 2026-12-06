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
# focus on cross-world coupling: incenters+orthocenters vs {E,F,P,Q,O}
centers=['IA','IB','IC','ID','HA','HB','HC','HD']
hubs=['E','F','P','Q','O']
alln=centers+hubs
out=open('japan_hits.txt','w')
nh=0
# collinear triples with at least one center and one hub
for t in itertools.combinations(alln,3):
    if not(set(t)&set(centers) and set(t)&set(hubs)): continue
    devs=[coll3v(s[t[0]],s[t[1]],s[t[2]]) for s in quads]
    if max(devs)<1e-9:
        out.write(f'COLL {t} {max(devs):.1e}\n');nh+=1
# concyc quadruples mixing worlds
for t in itertools.combinations(alln,4):
    if not(set(t)&set(centers) and set(t)&set(hubs)): continue
    devs=[concyc4(s[t[0]],s[t[1]],s[t[2]],s[t[3]]) for s in quads]
    if max(devs)<1e-9:
        out.write(f'CONCYC {t} {max(devs):.1e}\n');nh+=1
out.write(f'seed-level done {nh}\n');out.flush()
print('seed-level hits:',nh,flush=True)
# depth-1: line-intersections X(l1 x l2) with lines among alln, concyc with pairs among alln (must mix worlds)
lines=list(itertools.combinations(alln,2))
pairs=list(itertools.combinations(alln,2))
cnt=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for pr in pairs:
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=concyc4(X,s[pr[0]],s[pr[1]],s['Q'])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'XCQ {l1} x {l2} concyc Q,{pr} {mx:.1e}\n');out.flush()
            cnt+=1
print('X-concyc-Q hits:',cnt,flush=True)
# also X collinear with pairs
cnt2=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    for pr in pairs:
        if set(pr)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=coll3v(X,s[pr[0]],s[pr[1]])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'XCL {l1} x {l2} coll {pr} {mx:.1e}\n');out.flush()
            cnt2+=1
print('X-coll hits:',cnt2,flush=True)
out.close()
