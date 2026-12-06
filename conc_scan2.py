"""Concurrency scan v2: only non-seed intersections, tested against connector lines."""
import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle, time
from itertools import combinations
from bwcore import build5, randquads
t0=time.time()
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
def lineXb(P1,P2,P3,P4):
    x1,y1=P1[:,0],P1[:,1];x2,y2=P2[:,0],P2[:,1]
    x3,y3=P3[:,0],P3[:,1];x4,y4=P4[:,0],P4[:,1]
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    dm=np.where(np.abs(d)<1e-13,np.nan,d)
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/dm
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/dm
    return np.stack([px,py],1)
tom_idx=[i for i,k in enumerate(KEY) if k.endswith('tOm')]
seed_names=['A','B','C','D','E','F','P','Q','O']
seed_idx=[KEY.index(s) for s in seed_names if s in KEY]
def near_seed(Z):
    # Z is (NQ,2): True where within 1e-9 of ANY object
    res=np.zeros(len(Z),dtype=bool)
    for k in KEY:
        d=np.linalg.norm(Z-arr[k],axis=1)
        res|=(d<1e-9)
    return res
hits=[]
scan_lines=[]
for (i,j) in pairs:
    scan_lines.append((i,j))
nl=len(scan_lines)
for li,(i,j) in enumerate(scan_lines):
    for lj,(l,m) in enumerate(scan_lines):
        if lj<=li: continue
        if len({i,j,l,m})<4: continue
        if not any(x in tom_idx for x in (i,j,l,m)): continue
        Z=lineXb(arr[KEY[i]],arr[KEY[j]],arr[KEY[l]],arr[KEY[m]])
        valid=np.all(np.isfinite(Z),axis=1)
        if valid.sum()<NQ*0.9: continue
        collapse=near_seed(Z)
        frac_collapse=collapse[valid].mean()
        if frac_collapse>0.5: continue  # intersection usually collapses to seed — artifact
        # test Z against all other lines
        for (u,v) in scan_lines:
            if {u,v}&{i,j} or {u,v}&{l,m}: continue
            X1=arr[KEY[u]];X2=arr[KEY[v]]
            vv1=X2-X1;vv2=Z-X1
            num=np.abs(vv1[:,0]*vv2[:,1]-vv1[:,1]*vv2[:,0])
            den=np.linalg.norm(vv1,axis=1)*np.linalg.norm(vv2,axis=1)
            dev=num/np.maximum(den,1e-12)
            dev=dev[valid&(~collapse)]
            if len(dev)<NQ*0.5: continue
            frac=(dev<1e-9).mean()
            if frac>0.95:
                hits.append((((KEY[i],KEY[j]),(KEY[l],KEY[m])),(KEY[u],KEY[v]),float(frac),float(dev.max())))
print('non-seed-collapse concurrency hits:',len(hits))
seen=set()
for h in hits:
    key=(tuple(sorted([tuple(h[0][0]),tuple(h[0][1])])),h[1])
    if key in seen: continue
    seen.add(key)
    print('  ',h)
print('elapsed',time.time()-t0)
pickle.dump(hits,open('conc2_hits.pkl','wb'))
