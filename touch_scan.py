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
def touch_on_segment(A,B,C,P1,P2):
    # touchpoint of incircle of triangle ABC on segment P1P2 where P1P2 is one of the sides; generic: project incenter perpendicular
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    I=(a*A+b*B+c*C)/(a+b+c)
    v=P2-P1;n=np.linalg.norm(v)
    if n<1e-12: return None
    t=np.dot(I-P1,v)/(n*n)
    return P1+t*v
rng=np.random.RandomState(7)
quads=[]
while len(quads)<6:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    # add touchpoints of face-incircles on diagonals AC, BD
    A,B,C,D=s['A'],s['B'],s['C'],s['D']
    s['TA']=touch_on_segment(B,C,D,A,C)  # incircle of BCD on line AC hmm — the touchpoint where incircle of BCD meets... BCD has no AC side. use incircle of ABC on AC instead
    # proper: incircle of ABC touches AC; incircle of ACD touches AC; of ABD touches BD hmm — ABD doesn't contain AC. touchpoints on AC: from triangles ABC and ACD; on BD: from ABD and BCD
    s['TAC1']=touch_on_segment(A,B,C,A,C)
    s['TAC2']=touch_on_segment(A,C,D,A,C)
    s['TBD1']=touch_on_segment(A,B,D,B,D)
    s['TBD2']=touch_on_segment(B,C,D,B,D)
    if any(s[k] is None for k in ['TAC1','TAC2','TBD1','TBD2']): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','IA','IB','IC','ID','TAC1','TAC2','TBD1','TBD2']
out=open('touch_hits.txt','w')
nh=0
# collinear triples mixing touchpoints with Q/E/F/P
ts=['TAC1','TAC2','TBD1','TBD2']
hubs=['E','F','P','Q']
inc=['IA','IB','IC','ID']
alln=names
for t in itertools.combinations(alln,3):
    if not any(x in ts for x in t): continue
    if not any(x in hubs+inc for x in t): continue
    devs=[coll3v(s[t[0]],s[t[1]],s[t[2]]) for s in quads]
    if max(devs)<1e-10:
        out.write(f'COLL {t} {max(devs):.1e}\n');nh+=1
for t in itertools.combinations(alln,4):
    if not any(x in ts for x in t): continue
    if not any(x in hubs for x in t): continue
    devs=[concyc4(s[t[0]],s[t[1]],s[t[2]],s[t[3]]) for s in quads]
    if max(devs)<1e-10:
        out.write(f'CONCYC {t} {max(devs):.1e}\n');nh+=1
print('seed hits:',nh,flush=True)
# depth-1 X concyc/coll — touchpoint-involving lines
lines=list(itertools.combinations(alln,2))
pairs=list(itertools.combinations(alln,2))
cnt=0
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    if not any(x in ts for x in l1+l2): continue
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
            cnt+=1
print('X-coll hits:',cnt,flush=True)
out.close()
