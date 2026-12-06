import numpy as np, itertools
from japan_scan import rand_cyclic
rng=np.random.RandomState(7)
quads=[]
while len(quads)<6:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','IA','IB','IC','ID','HA','HB','HC','HD']
pairs=list(itertools.combinations(names,2))
def ang(s,l1,l2):
    # undirected angle between lines mod pi, as a canonical value via normalized cross/dot atan2
    v1=s[l1[1]]-s[l1[0]];v2=s[l2[1]]-s[l2[0]]
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-12 or n2<1e-12: return None
    return np.arctan2(abs(np.cross(v1,v2)),np.dot(v1,v2))
# scan equality of angles between two line-pairs, no shared endpoints, exclude parallel/perp (already scanned)
out=open('ang_hits.txt','w')
nh=0
lp2=list(itertools.combinations(pairs,2))
print('linepair combos:',len(lp2),flush=True)
done=0
for l1,l2 in lp2:
    done+=1
    if done%2000==0: print(done,flush=True)
    if set(l1)&set(l2): continue
    # angle at: we compare angle(l1 with axis) vs angle(l2 with axis)? simpler: directed angle of each line mod pi — equality of directions = parallel (done). instead compare ANGLE BETWEEN l1,l3 and l2,l4 hmm — expensive. here: test if angle(l1,l2) is CONSTANT across quads (fixed-angle invariant = strong theorem signature)
    vals=[]
    ok=True
    for s in quads:
        a=ang(s,l1,l2)
        if a is None: ok=False;break
        vals.append(a)
    if not ok: continue
    if max(vals)-min(vals)<1e-10:
        # constant angle — exclude trivial 0/pi/2 (par/perp already logged, but constant nonzero angle is interesting!)
        m=np.mean(vals)
        if m>0.02 and abs(m-np.pi/2)>0.02 and abs(m-np.pi/3)>1e-9 and abs(m-np.pi/4)>1e-9 and abs(m-np.pi/6)>1e-9:
            out.write(f'CONSTANG {l1} {l2} angle {m:.6f} var {max(vals)-min(vals):.1e}\n');nh+=1
        elif m>0.02 and abs(m-np.pi/2)>0.02:
            out.write(f'CONSTANG-special {l1} {l2} angle {m:.6f}\n')
print('constant-angle hits:',nh,flush=True)
out.close()
