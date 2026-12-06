import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np, pickle, time
from itertools import combinations
from bwcore import build5, randquads, ccen, lineX, incenter, foot
t0=time.time()
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build5(*q) for q in quads]
keys=[k for k in Vs[0] if isinstance(Vs[0].get(k),np.ndarray) and all(k in V and isinstance(V.get(k),np.ndarray) and np.all(np.isfinite(V[k])) for V in Vs)]
print('objects:',len(keys))
cvkeys=sorted(k for k in keys if k.startswith('cv'))
print('curvi objects present:',len(cvkeys))
arr={k:np.array([V[k] for V in Vs]) for k in keys}
kk=sorted(keys)
n=len(kk)
A=np.array([arr[k] for k in kk])
def worldof(k):
    if k.startswith('cv'): return 'curvi'
    if k in ('Q','E','F','P','O'): return 'proj'
    if k.startswith('i') or (k.startswith('t') and not k.startswith('tc')): return 'inc'
    return 'seed'
wl=np.array([worldof(k) for k in kk])
def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
def circ_batch(X1,X2,X3):
    A1,B1,C1=X1,X2,X3
    d=2*(A1[:,0]*(B1[:,1]-C1[:,1])+B1[:,0]*(C1[:,1]-A1[:,1])+C1[:,0]*(A1[:,1]-B1[:,1]))
    dm=np.where(np.abs(d)<1e-13,1e-13,d)
    a2=(A1*A1).sum(1);b2=(B1*B1).sum(1);c2=(C1*C1).sum(1)
    ux=(a2*(B1[:,1]-C1[:,1])+b2*(C1[:,1]-A1[:,1])+c2*(A1[:,1]-B1[:,1]))/dm
    uy=(a2*(C1[:,0]-B1[:,0])+b2*(A1[:,0]-C1[:,0])+c2*(B1[:,0]-A1[:,0]))/dm
    cc=np.stack([ux,uy],1)
    r=np.linalg.norm(A1-cc,axis=1)
    return cc,r,np.abs(d)>1e-11
# collinear scan with definitional exclusions: touchpoints on AC/BD trivially collinear with seeds on those lines
print('scanning collinear...')
hits=[]
for i in range(n):
    for j in range(i+1,n):
        v1=A[j]-A[i]
        n1v=np.linalg.norm(v1,axis=1)
        dy=A[:,:,1].T-A[i][:,1][:,None]
        dx=A[:,:,0].T-A[i][:,0][:,None]
        num=np.abs(v1[:,0,None]*dy-v1[:,1,None]*dx)
        denv=np.linalg.norm(A-A[i][None,:,:],axis=2).T
        den=n1v[:,None]*denv
        dev=num/np.maximum(den,1e-12)
        frac=(dev<1e-9).mean(0)
        for k in np.where(frac>0.95)[0]:
            if k in (i,j): continue
            tri=[kk[i],kk[j],kk[k]]
            ws=[worldof(x) for x in tri]
            if 'curvi' not in ws: continue
            if 'inc' not in ws and 'proj' not in ws: continue
            hits.append(('coll',tuple(sorted(tri)),float(frac[k]),float(dev[:,k].max())))
print('coll hits:',len(hits))
seen=set();collout=[]
for h in hits:
    if h[1] in seen: continue
    seen.add(h[1]);collout.append(h)
print('unique coll:',len(collout))
print('scanning concyc (all anchors, curvi present required)...')
chits=[]
seenq=set()
for i1 in range(n):
    for i2 in range(i1+1,n):
        for i3 in range(i2+1,n):
            trio=[kk[i1],kk[i2],kk[i3]]
            cc,r,msk=circ_batch(A[i1],A[i2],A[i3])
            if msk.sum()<NQ*0.9: continue
            dev=np.abs(np.linalg.norm(A-cc[None,:,:],axis=2)-r[None,:])
            dev=dev[:,msk]
            fracs=(dev<1e-9).mean(1)
            for ll in np.where(fracs>0.95)[0]:
                if ll in (i1,i2,i3): continue
                quad=tuple(sorted([kk[i1],kk[i2],kk[i3],kk[ll]]))
                if quad in seenq: continue
                ws=[worldof(x) for x in quad]
                if 'curvi' not in ws: continue
                if 'inc' not in ws and 'proj' not in ws: continue
                seenq.add(quad)
                chits.append((float(fracs[ll]),quad,float(dev[ll].max())))
print('concyc hits:',len(chits))
for f,nm,mx in sorted(chits,key=lambda x:-x[0])[:35]: print('  ',round(f,2),' '.join(nm),'%.0e'%mx)
pickle.dump({'coll':collout,'conc':chits},open('backward6_hits.pkl','wb'))
print('elapsed',time.time()-t0)
