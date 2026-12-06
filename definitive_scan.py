# definitive artifact-immune scan: cyclic quad + incenters/orthocenters/hubs
# filters inline: dup-lines excluded, EFxPO excluded, X-coincidence excluded, no Q in target pairs (Q only tested as 4th point against non-Q pairs)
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
while len(quads)<5:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','O','IA','IB','IC','ID','HA','HB','HC','HD']
dup={frozenset(('A','E')),frozenset(('B','E')),frozenset(('C','E')),frozenset(('D','E')),
     frozenset(('B','F')),frozenset(('C','F')),frozenset(('A','F')),frozenset(('D','F')),
     frozenset(('A','P')),frozenset(('C','P')),frozenset(('B','P')),frozenset(('D','P')),
     frozenset(('E','Q')),frozenset(('F','Q')),frozenset(('P','Q')),frozenset(('O','Q'))}
# note: lines through E-Q,F-Q,P-Q,O-Q are dup of EF or PO lines (classical collinearities)
lines=[l for l in itertools.combinations(names,2) if frozenset(l) not in dup]
print('lines:',len(lines),flush=True)
lpairs=[]
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    lpairs.append((l1,l2))
print('lpairs:',len(lpairs),flush=True)
# precompute valid X constructions: finite, non-coincident with seeds
valid=[]
for l1,l2 in lpairs:
    ok=True
    for s in quads:
        X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
        if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e3: ok=False;break
    if not ok: continue
    coincide=False
    for nm in names:
        c=all(np.linalg.norm(lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])-s[nm])<1e-8 for s in quads[:2])
        if c: coincide=True;break
    if coincide: continue
    valid.append((l1,l2))
print('valid X constructions:',len(valid),flush=True)
# target pairs: no Q (Q only as test point separately); ALSO exclude trivial pairs on same line
trivsets=[set(('A','B','E')),set(('C','D','E')),set(('B','C','F')),set(('A','D','F')),set(('A','C','P')),set(('B','D','P')),set(('E','F','Q')),set(('P','O','Q'))]
def trivpair(pr):
    for ts in trivsets:
        if pr[0] in ts and pr[1] in ts: return True
    return False
nonQ=[n for n in names if n!='Q']
pairs=[pr for pr in itertools.combinations(nonQ,2) if not trivpair(pr)]
out=open('definitive_hits.txt','w')
cnt=0;done=0
for l1,l2 in valid:
    done+=1
    if done%200==0: print(done,'/',len(valid),'hits',cnt,flush=True)
    for pr in pairs:
        if set(pr)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            dv=concyc4(X,s[pr[0]],s[pr[1]],s['Q'])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'XCQ {l1} x {l2} concyc {pr}+Q {mx:.1e}\n');out.flush()
            cnt+=1
print('Q-concyc hits:',cnt,flush=True)
# non-Q concyc: X concyc seed-triples mixing worlds
cnt2=0;done=0
centers=['IA','IB','IC','ID','HA','HB','HC','HD']
tris=[]
for tri in itertools.combinations(nonQ,3):
    if trivpair((tri[0],tri[1])) or trivpair((tri[0],tri[2])) or trivpair((tri[1],tri[2])): continue
    tris.append(tri)
print('tris:',len(tris),flush=True)
for l1,l2 in valid[:1500]:
    done+=1
    if done%100==0: print('ph2',done,'hits',cnt2,flush=True)
    for tri in tris:
        if set(tri)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads[:3]:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            dv=concyc4(X,s[tri[0]],s[tri[1]],s[tri[2]])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if not ok: continue
        ok=True;mx2=0
        for s in quads[3:]:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            mx2=max(mx2,concyc4(X,s[tri[0]],s[tri[1]],s[tri[2]]))
        if ok and mx2<1e-10:
            out.write(f'XCT {l1} x {l2} concyc {tri} {max(mx,mx2):.1e}\n');out.flush()
            cnt2+=1
print('triple concyc hits:',cnt2,flush=True)
out.close()
