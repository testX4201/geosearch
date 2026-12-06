"""Parallelism scan over connector lines of MIX-1 objects."""
import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle
from itertools import combinations
from bwcore import build5, randquads
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build5(*q) for q in quads]
KEY=['A','B','C','D','E','F','P','Q','O',
     'cvABtOm','cvCDtOm','cvBCtOm','cvDAtOm',
     'tPAB_P','tPCD_P','tPBC_P','tPDA_P',
     'cvABtAC','cvABtBD','cvCDtAC','cvCDtBD',
     'iPAB','iPCD','iPBC','iPDA']
KEY=[k for k in KEY if all(k in V and isinstance(V.get(k),np.ndarray) and np.all(np.isfinite(V[k])) for V in Vs)]
arr={k:np.array([V[k] for V in Vs]) for k in KEY}
pairs=list(combinations(range(len(KEY)),2))
def linedir(p1,p2):
    d=arr[p2]-arr[p1]
    return np.arctan2(d[:,1],d[:,0])
hits=[]
n=len(KEY)
tom_idx=[i for i,k in enumerate(KEY) if k.endswith('tOm')]
for ii,(i,j) in enumerate(pairs):
    for (l,m) in pairs[ii+1:]:
        if len({i,j,l,m})<4: continue
        if not any(x in tom_idx for x in (i,j,l,m)): continue
        a1=linedir(KEY[i],KEY[j]);a2=linedir(KEY[l],KEY[m])
        diff=np.abs((a1-a2)%(2*np.pi))
        diff=np.minimum(diff,2*np.pi-diff)
        diff=np.minimum(diff,np.abs(diff-np.pi))
        dev=np.abs(np.sin(diff))
        frac=(dev<1e-9).mean()
        if frac>0.9:
            hits.append(((KEY[i],KEY[j]),(KEY[l],KEY[m]),float(frac),float(dev.max())))
print('parallelism hits:',len(hits))
seen=set()
for h in hits[:40]:
    key=(h[0],h[1])
    if key in seen: continue
    seen.add(key)
    print('  ',h)
pickle.dump(hits,open('par_hits.pkl','wb'))
