"""Round 3: circles through P (or E,F) tangent to pairs of quad lines — non-linearizing tangency objects."""
import numpy as np, pickle, time
from itertools import combinations
src=open('backward_scan.py').read().split('t0=time.time()')[0]
exec(src)

def tangent_circles_through(P, l1p1, l1p2, l2p1, l2p2):
    """circles through point P tangent to lines l1, l2. Returns list of (center, radius)."""
    # angle bisectors of the two lines (in normalized form)
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        if n<1e-13: return None
        return np.array([a/n,b/n,c/n])
    l1=lnform(l1p1,l1p2);l2=lnform(l2p1,l2p2)
    if l1 is None or l2 is None: return []
    # parallel lines: center on midline; handle separately (skip if parallel)
    if abs(l1[0]*l2[1]-l1[1]*l2[0])<1e-9: return []
    out=[]
    for sgn in (1,-1):
        # bisector: l1 - sgn*l2 direction — points where signed dist to l1 equals sgn times to l2
        # center satisfies: a1x+b1y+c1 = sgn*(a2x+b2y+c2)  => (a1-sgn*a2)x+(b1-sgn*b2)y + (c1-sgn*c2)=0
        bis=(l1-sgn*l2)
        if np.hypot(bis[0],bis[1])<1e-12: continue
        # parametrize bisector line: point + t*dir
        # a point on it: solve bis·[x,y,1]=0 plus arbitrary: use projection of origin
        nrm=np.hypot(bis[0],bis[1])
        p0=np.array([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=np.array([-bis[1],bis[0]])/nrm
        # c(t)=p0+t d; radius = |dist to l1| = |l1·[c,1]|; require |c-P|^2 = dist^2
        # define f(t)=|c-P|^2 - (l1·[c,1])^2 = 0 — quadratic
        def cf(t):
            return p0+t*d
        # expand coefficients numerically
        ts=np.polynomial.polynomial.polyroots if False else None
        # do it analytically: c = p0 + t d
        # |c-P|^2 = t^2 + 2t d·(p0-P) + |p0-P|^2   (d unit)
        # g(t) = l1·[c,1] = (l1·[d,0]) t + l1·[p0,1]
        dd=d@(p0-P); qq=(p0-P)@(p0-P)
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        # t^2 + 2 dd t + qq = (g1 t + g0)^2 = g1^2 t^2 + 2 g0 g1 t + g0^2
        Aq=1-g1*g1; Bq=2*(dd-g0*g1); Cq=qq-g0*g0
        if abs(Aq)<1e-12:
            if abs(Bq)<1e-12: continue
            rts=[-Cq/Bq]
        else:
            disc=Bq*Bq-4*Aq*Cq
            if disc<0: continue
            sq=np.sqrt(max(disc,0))
            rts=[(-Bq+sq)/(2*Aq),(-Bq-sq)/(2*Aq)]
        for t in rts:
            c=cf(t)
            r=abs(g1*t+g0)
            if r>1e-9 and np.linalg.norm(c-P)<1e6:
                out.append((c,r))
    return out

def build3(A,B,C,D):
    V=build(A,B,C,D)
    P=V['P']
    if P is None: return V
    lines={'AB':('A','B'),'BC':('B','C'),'CD':('C','D'),'DA':('D','A'),'AC':('A','C'),'BD':('B','D')}
    lkeys=list(lines)
    for i,(l1) in enumerate(lkeys):
        for l2 in lkeys[i+1:]:
            x1,y1=lines[l1];x2,y2=lines[l2]
            if V[x1] is None or V[y1] is None or V[x2] is None or V[y2] is None: continue
            sols=tangent_circles_through(P,V[x1],V[y1],V[x2],V[y2])
            # consistent branch ordering: sort by projection of center on line1 direction
            d1=V[y1]-V[x1]
            n1=np.linalg.norm(d1)
            if n1>1e-12 and len(sols)>=2:
                sols=sorted(sols,key=lambda cr: (cr[0]@d1)/n1)
            for si,(c,r) in enumerate(sols[:2]):
                V['tc%s%s_%d'%(l1,l2,si)]=c
    return V
t0=time.time()
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build3(*q) for q in quads]
keys=[k for k in Vs[0] if all(k in V and V[k] is not None and np.all(np.isfinite(V[k])) for V in Vs)]
print('objects:',len(keys))
print('tangent-circle centers present:',sorted(k for k in keys if k.startswith('tc'))[:20])
arr={k:np.array([V[k] for V in Vs]) for k in keys}
# check consistency: are the tc objects well-defined across quads (same branch)? quick sanity: spread small?
for k in sorted(k for k in keys if k.startswith('tc'))[:4]:
    a=arr[k]
    print(k,'mean radius of variation across quads:',np.abs(a-a.mean(0)).max())
pickle.dump({'keys':keys},open('bw3_keys.pkl','wb'))
print('elapsed',time.time()-t0)


# SCAN: collinear triples + concyc quads mixing tangent-centers with proj world and seeds
kk=sorted(keys)
n=len(kk)
A=np.array([arr[k] for k in kk])
def worldof(k):
    if k.startswith('tc'): return 'tc'
    if k in ('Q','E','F','P','O'): return 'proj'
    return 'seed'
wl=np.array([worldof(k) for k in kk])
def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
hits=[]
print('scanning collinear...')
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
            if 'tc' not in ws: continue
            if 'proj' not in ws: continue
            hits.append(('coll',tuple(sorted(tri)),float(frac[k]),float(dev[:,k].max())))
print('coll hits:',len(hits))
seen=set()
for h in hits:
    if h[1] in seen: continue
    seen.add(h[1]);print('  ',h)
# concyc scan anchored at tc objects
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
tcidx=[i for i in range(n) if worldof(kk[i])=='tc']
chits=[]
print('scanning concyc tc-anchored...')
for ii in tcidx:
    others=[i for i in range(n) if i!=ii]
    for c1 in range(len(others)):
        for c2 in range(c1+1,len(others)):
            jj,kk2=others[c1],others[c2]
            cc,r,msk=circ_batch(A[ii],A[jj],A[kk2])
            if msk.sum()<NQ*0.9: continue
            dev=np.abs(np.linalg.norm(A-cc[None,:,:],axis=2)-r[None,:])
            dev=dev[:,msk]
            fracs=(dev<1e-9).mean(1)
            for ll in np.where(fracs>0.95)[0]:
                if ll in (ii,jj,kk2): continue
                quad=[kk[ii],kk[jj],kk[kk2],kk[ll]]
                ws=[worldof(x) for x in quad]
                if 'proj' not in ws: continue
                chits.append((float(fracs[ll]),tuple(sorted(quad)),float(dev[ll].max())))
seen=set();uc=[]
for f,nm,mx in chits:
    if nm in seen: continue
    seen.add(nm);uc.append((f,nm,mx))
print('concyc hits:',len(uc))
for f,nm,mx in sorted(uc,key=lambda x:-x[0])[:20]: print('  ',round(f,2),' '.join(nm),'%.0e'%mx)
pickle.dump({'coll':hits,'conc':uc},open('backward3_hits.pkl','wb'))
print('scan done')
