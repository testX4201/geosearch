"""Concurrency scan: intersections of connector lines, tested against all connector lines (aligned fp64)."""
import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle, time
from itertools import combinations
from bwcore import build5, randquads, lineX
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
print('key objects:',len(KEY))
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
# lines involving at least one tOm object
tom_idx=[i for i,k in enumerate(KEY) if k.endswith('tOm')]
hits=[]
# scan: for line pairs sharing NO endpoint, compute intersection Z, test Z on all other lines through pairs
# restrict: at least one of the two lines involves a tOm object
count=0
for (i,j) in pairs:
    for (l,m) in pairs:
        if len({i,j,l,m})<4: continue
        # require at least one tOm among the four endpoints
        if not any(x in tom_idx for x in (i,j,l,m)): continue
        Z=lineXb(arr[KEY[i]],arr[KEY[j]],arr[KEY[l]],arr[KEY[m]])
        # valid?
        valid=np.all(np.isfinite(Z),axis=1)
        if valid.sum()<NQ*0.9: continue
        # test Z against all lines (u,v) disjoint-ish
        for (u,v) in pairs:
            if u in (i,j,l,m) and v in (i,j,l,m): continue
            X1=arr[KEY[u]];X2=arr[KEY[v]]
            vv1=X2-X1;vv2=Z-X1
            num=np.abs(vv1[:,0]*vv2[:,1]-vv1[:,1]*vv2[:,0])
            den=np.linalg.norm(vv1,axis=1)*np.linalg.norm(vv2,axis=1)
            dev=num/np.maximum(den,1e-12)
            dev=dev[valid]
            frac=(dev<1e-9).mean()
            if frac>0.95:
                hits.append((tuple(sorted([(KEY[i],KEY[j]),(KEY[l],KEY[m])])),(KEY[u],KEY[v]),float(frac),float(dev.max())))
print('raw concurrency hits:',len(hits))
# dedupe
seen=set();out=[]
for h in hits:
    t=(h[0],h[1])
    if t in seen: continue
    seen.add(t);out.append(h)
print('unique:',len(out))
for h in out[:25]: print('  ',h)
pickle.dump(out,open('conc_hits.pkl','wb'))
print('elapsed',time.time()-t0)
