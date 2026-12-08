"""Focused verification of w9-host PERP candidates: 30 worlds, acute+obtuse."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from laneQ_scan import build_laneQ, flatten, get_center

def perp(p,tri):
    x,y,z=[p[k] for k in tri]
    v1=x-y;v2=z-y
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 9.0
    return abs(v1@v2)/(n1*n2)

rng=np.random.RandomState(77)
CANDS=[('A','M1','P'),('A','M1','X'),('G','M1','X'),('H','M1','Z'),('A','M2','W'),('H','M2','W'),('O','X','Z')]
res={c:[] for c in CANDS}
nw=0
tries=0
while nw<30 and tries<600:
    tries+=1
    q=norm_tri(rng)
    A,B,C=q
    H=get_center('H',A,B,C)
    p=build_laneQ(A,B,C,H,'w9')
    if p is None: continue
    f=flatten(p)
    if len(f)<8 or 'M1' not in f or 'M2' not in f: continue
    nw+=1
    for c in CANDS:
        if all(k in f for k in c):
            res[c].append(perp(f,c))
print('worlds:',nw)
for c in CANDS:
    if res[c]:
        print(c,'max %.2e med %.2e n=%d'%(max(res[c]),sorted(res[c])[len(res[c])//2],len(res[c])))
