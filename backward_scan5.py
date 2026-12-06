"""Round 5: curvilinear incircles (tangent to AC, BD, internally to Omega) x ordinary incircles — supervisor's non-linearizing seed."""
import numpy as np, pickle, time
from itertools import combinations
src=open('backward_scan.py').read().split('t0=time.time()')[0]
exec(src)

def curvi_incircle(A,B,C,D,quad_pts):
    """circle tangent to lines AC, BD and internally tangent to unit circle, in wedge of arc AB (the side of chord AB not containing C,D... approximate by region).
    Returns dict with center, r, touchpoints on AC, BD, Omega. Multiple solutions possible; pick the one whose center is in the wedge near chord AB."""
    P=lineX(A,C,B,D)
    if P is None: return None
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        if n<1e-13: return None
        return np.array([a/n,b/n,c/n])
    l1=lnform(A,C);l2=lnform(B,D)
    if l1 is None or l2 is None: return None
    if abs(l1[0]*l2[1]-l1[1]*l2[0])<1e-9: return None
    out=[]
    for sgn in (1,-1):
        bis=(l1-sgn*l2)
        if np.hypot(bis[0],bis[1])<1e-12: continue
        nrm=np.hypot(bis[0],bis[1])
        p0=np.array([-bis[0]*bis[2],-bis[1]*bis[2]])/(nrm*nrm)
        d=np.array([-bis[1],bis[0]])/nrm
        # center c=p0+t d; radius = dist to l1 = |l1·[c,1]|; internal tangency: |c| = 1 - r (requires r<1)
        # solve |c|^2 = (1 - |g(t)|)^2 where g(t)=signed dist to l1 = g1 t + g0
        g1=l1[0]*d[0]+l1[1]*d[1]
        g0=l1[0]*p0[0]+l1[1]*p0[1]+l1[2]
        # |c|^2 = t^2 + 2 (p0·d) t + |p0|^2
        pd=p0@d;p2=p0@p0
        # case r = +(g1 t+g0) or -(g1 t+g0): handle sign s2
        for s2 in (1,-1):
            # r = s2*(g1 t + g0) must be positive eventually
            # t^2 + 2 pd t + p2 = (1 - s2 g1 t - s2 g0)^2 = (s2 g1)^2 t^2 + 2 s2 g1 (s2 g0 -1) t + (s2 g0 -1)^2
            # hmm expand RHS: (1 - s2(g1 t+g0))^2 = 1 -2 s2 (g1 t+g0) + (g1 t+g0)^2
            Aq=1-g1*g1
            Bq=2*pd+2*s2*g1-2*g1*g0*s2*0 # careful: expand properly below
            # LHS-RHS: t^2+2pd t+p2 -1 +2 s2(g1 t+g0) - (g1^2 t^2 + 2 g0 g1 t + g0^2)=0
            Aq=1-g1*g1
            Bq=2*pd+2*s2*g1-2*g0*g1
            Cq=p2-1+2*s2*g0-g0*g0
            if abs(Aq)<1e-12:
                if abs(Bq)<1e-12: continue
                rts=[-Cq/Bq]
            else:
                disc=Bq*Bq-4*Aq*Cq
                if disc<0: continue
                sq=np.sqrt(max(disc,0))
                rts=[(-Bq+sq)/(2*Aq),(-Bq-sq)/(2*Aq)]
            for t in rts:
                c=p0+t*d
                r=s2*(g1*t+g0)
                if r<1e-9 or r>2: continue
                if abs(np.linalg.norm(c)-(1-r))>1e-6: continue
                # touchpoints
                f1=foot(c,A,C);f2=foot(c,B,D)
                cn=np.linalg.norm(c)
                tom=c/cn if cn>1e-12 else None
                out.append({'center':c,'r':r,'tAC':f1,'tBD':f2,'tOm':tom,'bis':(sgn,s2),'t':t})
    if not out: return None
    # pick solution whose touchpoint on Omega is nearest to arc-midpoint of AB (the arc not containing C,D — approximate by midpoint of minor arc)
    abmid=(A+B)/2
    n=np.linalg.norm(abmid)
    if n<1e-9: return None
    abmid=abmid/n
    best=min(out,key=lambda s: np.linalg.norm(s['tOm']-abmid) if s['tOm'] is not None else 99)
    return best

def build5(A,B,C,D):
    V=build(A,B,C,D)
    for lbl,(x,y) in (('AB',(A,B)),('CD',(C,D)),('BC',(B,C)),('DA',(D,A))):
        s=curvi_incircle(x,y,C,D,(A,B,C,D)) if lbl in ('AB','CD') else curvi_incircle(x,y,A,D,(A,B,C,D))
        # simpler: curvi for wedge of chord xy: tangent lines are ALWAYS AC,BD
        s=curvi_incircle(x,y,C,D,(A,B,C,D))
        if s:
            V['cv'+lbl]=s['center']
            V['cv'+lbl+'r']=s['r']
            for kk in ('tAC','tBD','tOm'):
                if s[kk] is not None: V['cv'+lbl+kk]=s[kk]
    return V

t0=time.time()
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[]
for q in quads:
    V=build5(*q)
    Vs.append(V)
keys=[k for k in Vs[0] if not k.startswith('_') and isinstance(Vs[0].get(k),np.ndarray) and all(k in V and isinstance(V.get(k),np.ndarray) and np.all(np.isfinite(V[k])) for V in Vs)]
print('objects:',len(keys))
cvkeys=sorted(k for k in keys if k.startswith('cv'))
print('curvi objects:',cvkeys)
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
# quick sanity: verify curvi circle actually tangent: print residuals
V0=Vs[0]
for k in cvkeys[:2]:
    if k.endswith(('tAC','tBD','tOm')): continue
    if k+'r' in V0 or True: pass
print('sanity: cvAB exists:', 'cvAB' in V0)
hits=[]
print('scanning collinear (curvi-coupled)...')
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
seen=set()
for h in hits:
    if h[1] in seen: continue
    seen.add(h[1]);print('  ',h)
print('scanning concyc (curvi-anchored)...')
cvidx=[i for i in range(n) if worldof(kk[i])=='curvi']
chits=[]
for ii in cvidx:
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
                if 'inc' not in ws and 'proj' not in ws: continue
                chits.append((float(fracs[ll]),tuple(sorted(quad)),float(dev[ll].max())))
seen=set();uc=[]
for f,nm,mx in chits:
    if nm in seen: continue
    seen.add(nm);uc.append((f,nm,mx))
print('concyc hits:',len(uc))
for f,nm,mx in sorted(uc,key=lambda x:-x[0])[:20]: print('  ',round(f,2),' '.join(nm),'%.0e'%mx)
pickle.dump({'coll':hits,'conc':uc},open('backward5_hits.pkl','wb'))
print('elapsed',time.time()-t0)
