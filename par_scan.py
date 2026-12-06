import numpy as np, itertools
from japan_scan import rand_cyclic
from tangential_scan import lineX, circle3
rng=np.random.RandomState(7)
quads=[]
while len(quads)<8:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','O','IA','IB','IC','ID','HA','HB','HC','HD']
pairs=list(itertools.combinations(names,2))
out=open('par_hits.txt','w')
nh=0
def dirdev(s,l1,l2):
    v1=s[l1[1]]-s[l1[0]];v2=s[l2[1]]-s[l2[0]]
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-12 or n2<1e-12: return 1.0
    return abs(np.cross(v1,v2))/n1/n2
for l1,l2 in itertools.combinations(pairs,2):
    if set(l1)&set(l2): continue
    devs=[dirdev(s,l1,l2) for s in quads]
    if max(devs)<1e-10:
        out.write(f'PAR {l1} || {l2} {max(devs):.1e}\n');nh+=1
print('parallel hits:',nh,flush=True)
# perpendicularity scan
nh2=0
def perpdev(s,l1,l2):
    v1=s[l1[1]]-s[l1[0]];v2=s[l2[1]]-s[l2[0]]
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-12 or n2<1e-12: return 1.0
    return abs(np.dot(v1,v2))/n1/n2
for l1,l2 in itertools.combinations(pairs,2):
    devs=[perpdev(s,l1,l2) for s in quads]
    if max(devs)<1e-10:
        out.write(f'PERP {l1} _|_ {l2} {max(devs):.1e}\n');nh2+=1
print('perp hits:',nh2,flush=True)
out.close()
