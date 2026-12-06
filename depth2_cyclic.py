import numpy as np, itertools, json
from japan_scan import rand_cyclic
from tangential_scan import lineX, circle3
def concyc4(p1,p2,p3,p4):
    c,r=circle3(p1,p2,p3)
    if c is None: return 1.0
    return abs(np.linalg.norm(p4-c)-r)/max(r,1e-9)
rng=np.random.RandomState(7)
quads=[]
while len(quads)<5:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','O','IA','IB','IC','ID','HA','HB','HC','HD']
dup={frozenset(('A','E')):'AB',frozenset(('B','E')):'AB',frozenset(('C','E')):'CD',frozenset(('D','E')):'CD',
     frozenset(('B','F')):'BC',frozenset(('C','F')):'BC',frozenset(('A','F')):'AD',frozenset(('D','F')):'AD',
     frozenset(('A','P')):'AC',frozenset(('C','P')):'AC',frozenset(('B','P')):'BD',frozenset(('D','P')):'BD'}
lines=[l for l in itertools.combinations(names,2) if frozenset(l) not in dup]
# level-1 X-points: intersect non-dup line pairs, keep only those finite & non-coinciding with seeds across all quads
lpairs=[]
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    if set(l1)==set(('E','F')) and set(l2)==set(('P','O')): continue
    lpairs.append((l1,l2))
print('lpairs:',len(lpairs),flush=True)
valid=[]
for idx,(l1,l2) in enumerate(lpairs):
    ok=True
    for s in quads:
        X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
        if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e3: ok=False;break
    if not ok: continue
    # coincidence check
    coincide=False
    for nm in names:
        if all(np.linalg.norm(lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])-s[nm])<1e-8 for s in quads):
            coincide=True;break
    if coincide: continue
    valid.append((l1,l2))
print('valid non-degenerate X-points:',len(valid),flush=True)
json.dump([[list(a),list(b)] for a,b in valid],open('valid_x.json','w'))
# scan: pairs of X-points + one seed collinear? too big. instead: X + seedpair concyc scan, restricted: seeds = vertices+incenters+Q
out=open('depth2_hits.txt','w')
seeds2=['A','B','C','D','IA','IB','IC','ID','Q']
pairs2=list(itertools.combinations(seeds2,2))
cnt=0;done=0
for l1,l2 in valid:
    done+=1
    if done%100==0: print(done,'/',len(valid),'hits',cnt,flush=True)
    for pr in pairs2:
        if set(pr)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            dv=concyc4(X,s[pr[0]],s[pr[1]],s['Q'])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'X2 {l1} x {l2} concyc {pr},Q {mx:.1e}\n');out.flush()
            cnt+=1
print('depth2 hits with Q:',cnt,flush=True)
out.close()
