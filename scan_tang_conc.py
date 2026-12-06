import numpy as np, pickle, time
from itertools import combinations
from tangential_scan import build_seeds, circle3, lineX
t0=time.time()
rng=np.random.RandomState(42)
quadlist=[]
while len(quadlist)<25:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.35 or max(gaps)>3.6: continue
    seeds=build_seeds(angs)
    if seeds is not None: quadlist.append(seeds)
print('built',len(quadlist))
names=['A','B','C','D','I','K','L','M','N','E','F','P','Q']
arr={nm:np.array([s[nm] for s in quadlist]) for nm in names}
nq=len(quadlist)
def circ_batch(X1,X2,X3):
    A,B,C=X1,X2,X3
    d=2*(A[:,0]*(B[:,1]-C[:,1])+B[:,0]*(C[:,1]-A[:,1])+C[:,0]*(A[:,1]-B[:,1]))
    dm=np.where(np.abs(d)<1e-13,1e-13,d)
    a2=(A*A).sum(1);b2=(B*B).sum(1);c2=(C*C).sum(1)
    ux=(a2*(B[:,1]-C[:,1])+b2*(C[:,1]-A[:,1])+c2*(A[:,1]-B[:,1]))/dm
    uy=(a2*(C[:,0]-B[:,0])+b2*(A[:,0]-C[:,0])+c2*(B[:,0]-A[:,0]))/dm
    cc=np.stack([ux,uy],1)
    r=np.linalg.norm(A-cc,axis=1)
    return cc,r,np.abs(d)>1e-11
# rebuild d1 objects same as scan_tang2
hubpairs=[]
for x in ['Q','I','P','E','F']:
    for y in names:
        if y!=x: hubpairs.append((x,y))
sidepairs=[('A','B'),('B','C'),('C','D'),('D','A'),('A','C'),('B','D'),('K','M'),('L','N'),('K','L'),('M','N'),('K','N'),('L','M')]
d2={}
for x,y in hubpairs:
    for z,w in sidepairs:
        nm='%s%s_%s%s'%(x,y,z,w)
        pts=[];ok=True
        for s in quadlist:
            pt=lineX(s[x],s[y],s[z],s[w])
            if pt is None: ok=False;break
            pts.append(pt)
        if ok:
            a=np.array(pts)
            if np.all(np.isfinite(a)) and np.abs(a).max()<1e4:
                coincide=False
                for sn in names:
                    sa=np.array([s[sn] for s in quadlist])
                    if np.abs(a-sa).max()<1e-9: coincide=True;break
                if not coincide: d2[nm]=a
print('d1 objects:',len(d2))
alld=dict(arr);alld.update(d2)
d1names=list(d2.keys())
polarw={'I','K','L','M','N'}
miqw={'Q','E','F','P'}
def crossworld_refs(objs):
    refs=set()
    for x in objs:
        if '_' in x:
            for pair in (x.split('_')[0],x.split('_')[1]):
                refs.add(pair[0]);refs.add(pair[1])
        else: refs.add(x)
    return refs
hits=[]
# 3 seeds + 1 d1
for s3 in combinations(names,3):
    X=[arr[s] for s in s3]
    cc,r,msk=circ_batch(*X)
    if msk.sum()<nq*0.9: continue
    for x in d1names:
        refs=crossworld_refs(list(s3)+[x])
        if not (refs&polarw) or not (refs&miqw): continue
        dev=np.abs(np.linalg.norm(alld[x]-cc,axis=1)-r)[msk]
        frac=(dev<1e-9).mean()
        if frac>0.95:
            hits.append((frac,tuple(sorted(s3)+[x] if x not in s3 else s3),float(dev.max()),x))
print('3+1 concyc hits:',len(hits))
for f,nm,mx,x in sorted(hits,key=lambda z:-z[0])[:20]:
    print('  ',round(f,2),nm,'%.0e'%mx)
pickle.dump(hits,open('tang_conc_hits.pkl','wb'))
print('elapsed',time.time()-t0)
