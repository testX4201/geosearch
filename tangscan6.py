"""Circle-circle tangency scan with corrected curvi objects."""
import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle
from itertools import combinations
from bwcore import build5, randquads, ccen, incenter, foot
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build5(*q) for q in quads]
def inrad(V,nm):
    i=V[nm]
    return i
# build circles: (center_arr, radius_arr) per name
circles={}
# Omega
circles['Omega']=(np.zeros((NQ,2)),np.ones(NQ))
# 6pt circle E side and F side
ccs=[];rrs=[]
for V in Vs:
    cc=ccen(V['E'],V['Q'],V['tPAB_P']);ccs.append(cc);rrs.append(np.linalg.norm(V['E']-cc))
circles['circE']=(np.array(ccs),np.array(rrs))
ccs=[];rrs=[]
for V in Vs:
    cc=ccen(V['F'],V['Q'],V['tPBC_P']);ccs.append(cc);rrs.append(np.linalg.norm(V['F']-cc))
circles['circF']=(np.array(ccs),np.array(rrs))
# curvi circles: center + radius (center to tOm distance)
for w in ['cvAB','cvCD','cvBC','cvDA']:
    cen=[];rr=[]
    ok=True
    for V in Vs:
        c=V.get(w);t=V.get(w+'tOm')
        if c is None or t is None: ok=False;break
        cen.append(c);rr.append(np.linalg.norm(c-t))
    if ok: circles[w]=(np.array(cen),np.array(rr))
# incircles of P-triangles: center + radius = dist to touchpoint
for tri,nm in [('PAB','iPAB'),('PCD','iPCD'),('PBC','iPBC'),('PDA','iPDA')]:
    cen=[];rr=[]
    for V in Vs:
        i=V[nm];t=V['t'+tri+'_P']
        cen.append(i);rr.append(np.linalg.norm(i-t))
    circles['inc'+tri]=(np.array(cen),np.array(rr))
print('circles:',len(circles))
hits=[]
names=list(circles)
for n1,n2 in combinations(names,2):
    c1,r1=circles[n1];c2,r2=circles[n2]
    d=np.linalg.norm(c1-c2,axis=1)
    # internal or external tangency
    dev_ext=np.abs(d-(r1+r2))/np.maximum(r1+r2,1e-9)
    dev_int=np.abs(d-np.abs(r1-r2))/np.maximum(np.abs(r1-r2),1e-9)
    for tag,dev in [('ext',dev_ext),('int',dev_int)]:
        frac=(dev<1e-9).mean()
        if frac>0.9:
            hits.append((n1,n2,tag,float(frac),float(dev.max())))
        elif (dev<1e-9).sum()>0:
            hits.append((n1,n2,tag+'-partial',float((dev<1e-9).mean()),float(dev.min())))
print('tangency hits:')
for h in hits: print('  ',h)
