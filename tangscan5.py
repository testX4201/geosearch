import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle
from bwcore import build5, randquads
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build5(*q) for q in quads]
# circles: curvi (center in cvXX, radius need recompute: r = dist to touchpoint tAC)
circs={}
for lbl in ('AB','CD','BC','DA'):
    cs=[];rs=[];ok=True
    for V in Vs:
        if 'cv'+lbl not in V or 'cv'+lbl+'tAC' not in V: ok=False;break
        c=V['cv'+lbl];r=np.linalg.norm(c-V['cv'+lbl+'tAC'])
        cs.append(c);rs.append(r)
    if ok: circs['cv_'+lbl]=(np.array(cs),np.array(rs))
# incircles of subtriangles
def circof(V,tn):
    ic=V.get('i'+tn)
    if ic is None: return None
    for k in V:
        if k.startswith('t'+tn+'_'):
            return ic,np.linalg.norm(ic-V[k])
    return None
tris=['PAB','PCD','PBC','PDA','EBC','EAD','FAB','FCD']
for tn in tris:
    cs=[];rs=[];ok=True
    for V in Vs:
        co=circof(V,tn)
        if co is None: ok=False;break
        cs.append(co[0]);rs.append(co[1])
    if ok: circs['inc_'+tn]=(np.array(cs),np.array(rs))
# Omega
circs['Omega']=(np.array([np.array([0.0,0.0])]*len(Vs)),np.ones(len(Vs)))
cnames=list(circs)
print('circles:',cnames)
hits=[]
for i in range(len(cnames)):
    for j in range(i+1,len(cnames)):
        c1,r1=circs[cnames[i]];c2,r2=circs[cnames[j]]
        d=np.linalg.norm(c1-c2,axis=1)
        dev_ext=np.abs(d-(r1+r2))/np.maximum(r1+r2,1e-9)
        dev_int=np.abs(d-np.abs(r1-r2))/np.maximum(np.abs(r1-r2),1e-9)
        fe=(dev_ext<1e-8).mean();fi=(dev_int<1e-8).mean()
        if fe>0.9: hits.append(('EXT-TANGENT',cnames[i],cnames[j],round(float(fe),3),float(dev_ext.max())))
        if fi>0.9: hits.append(('INT-TANGENT',cnames[i],cnames[j],round(float(fi),3),float(dev_int.max())))
print('tangency hits:',len(hits))
for h in hits: print('  ',h)
pickle.dump(hits,open('tangscan5_hits.pkl','wb'))
