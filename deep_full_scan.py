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
lines=list(itertools.combinations(names,2))
pairs=list(itertools.combinations(names,2))
out=open('deepfull_hits.txt','w')
# exclude artifact line-pairs: EF x PO (=Q), and pairs sharing endpoints
cnt=0;tested=0
lpairs=[]
for l1,l2 in itertools.combinations(lines,2):
    if set(l1)&set(l2): continue
    if {l1,l2}=={('E','F'),('P','O')} or (set(l1)==set(('E','F')) and set(l2)==set(('P','O'))): continue
    lpairs.append((l1,l2))
print('line pairs:',len(lpairs),flush=True)
# scan: X concyc with vertex-involving triples mixing construction worlds (the cross-world zone)
# target: X + two seeds from {A,B,C,D} + one from {IA..ID,Q} concyc — the coupling signature
verts=['A','B','C','D']
couple=['IA','IB','IC','ID','HA','HB','HC','HD','Q']
targets=[]
for v1,v2 in itertools.combinations(verts,2):
    for cpl in couple:
        targets.append((v1,v2,cpl))
for c1x,c2x in itertools.combinations(couple,2):
    for v in verts:
        targets.append((v,c1x,c2x))
print('targets:',len(targets),flush=True)
done=0
for l1,l2 in lpairs:
    done+=1
    if done%500==0: print(done,'/',len(lpairs),'hits',cnt,flush=True)
    # quick prefilter on first quad
    s=quads[0]
    X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
    if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: continue
    for tri in targets:
        if set(tri)&(set(l1)|set(l2)): continue
        ok=True;mx=0
        for s in quads:
            X=lineX(s[l1[0]],s[l1[1]],s[l2[0]],s[l2[1]])
            if X is None or not np.all(np.isfinite(X)) or np.linalg.norm(X)>1e4: ok=False;break
            dv=concyc4(X,s[tri[0]],s[tri[1]],s[tri[2]])
            mx=max(mx,dv)
            if mx>1e-10: ok=False;break
        if ok:
            out.write(f'XC {l1} x {l2} concyc {tri} {mx:.1e}\n');out.flush()
            cnt+=1
print('done. hits:',cnt,flush=True)
out.close()
