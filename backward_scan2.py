"""Round 2: non-linearizing mixtures — incenters AND excenters of the 8 subtriangles,
plus cross-pairings (P-triangle objects x E/F-triangle objects)."""
import numpy as np, pickle, time
from itertools import combinations
src=open('backward_scan.py').read().split('t0=time.time()')[0]
exec(src)
def excenter(A,B,C,opp):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    if opp==0: return (-a*A+b*B+c*C)/(-a+b+c)
    if opp==1: return (a*A-b*B+c*C)/(a-b+c)
    return (a*A+b*B-c*C)/(a+b-c)
def build2(A,B,C,D):
    V=build(A,B,C,D)
    tris={'PAB':('P','A','B'),'PCD':('P','C','D'),'PBC':('P','B','C'),'PDA':('P','D','A'),
          'EBC':('E','B','C'),'EAD':('E','A','D'),'FAB':('F','A','B'),'FCD':('F','C','D')}
    for tn,(x,y,z) in tris.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None: continue
        for oi,lbl in ((0,'x'+x),(1,'x'+y),(2,'x'+z)):
            ec=excenter(X,Y,Z,oi)
            V['e%s_%s'%(tn,lbl)]=ec
            # touchpoint of excircle on the side lines: foot of perpendicular
            for slbl,(P1,P2) in ((x,(Y,Z)),(y,(X,Z)),(z,(X,Y))):
                fp=foot(ec,P1,P2)
                if fp is not None:
                    V['te%s_%s_%s'%(tn,lbl,slbl)]=fp
    return V
t0=time.time()
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build2(*q) for q in quads]
keys=[k for k in Vs[0] if all(k in V and V[k] is not None and np.all(np.isfinite(V[k])) for V in Vs)]
print('objects:',len(keys))
arr={k:np.array([V[k] for V in Vs]) for k in keys}
kk=sorted(keys)
n=len(kk)
A=np.array([arr[k] for k in kk])
def worldof(k):
    if k.startswith('i') or k.startswith('tP') or k.startswith('tE') or k.startswith('tF'): return 'inc'
    if k.startswith('e') or k.startswith('te'): return 'exc'
    if k in ('Q','E','F','P','O'): return 'proj'
    return 'seed'
def trisrc(k):
    for tn in ('PAB','PCD','PBC','PDA','EBC','EAD','FAB','FCD'):
        if tn in k: return tn
    return None
def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
hits=[]
print('collinear scan...')
wl=np.array([worldof(k) for k in kk])
for i in range(n):
    for j in range(i+1,n):
        v1=A[j]-A[i]
        n1=np.linalg.norm(v1,axis=1)
        dy=A[:,:,1].T-A[i][:,1][:,None]
        dx=A[:,:,0].T-A[i][:,0][:,None]
        num=np.abs(v1[:,0,None]*dy-v1[:,1,None]*dx)
        denv=np.linalg.norm(A-A[i][None,:,:],axis=2).T
        den=n1[:,None]*denv
        dev=num/np.maximum(den,1e-12)
        frac=(dev<1e-9).mean(0)
        for k in np.where(frac>0.95)[0]:
            if k in (i,j): continue
            tri=[kk[i],kk[j],kk[k]]
            ws=[worldof(x) for x in tri]
            # must mix exc/inc worlds with proj or cross triangle families
            srcs={trisrc(x) for x in tri if trisrc(x)}
            if len(srcs)<2 and not any(w=='proj' for w in ws): continue
            if not any(w in ('inc','exc') for w in ws): continue
            if 'proj' not in ws and len(srcs)<2: continue
            # artifact: touchpoint objects whose foot-line contains both other points
            art=False
            for x in tri:
                if '_P' in x or True:
                    pass
            def footline_endpoints(x):
                # returns seed endpoint labels of the line the touchpoint lies on, if parseable
                # names: t<TRI>_<lbl> or te<TRI>_x<v>_<slbl>; triangle vertices are first 3 chars after t/te
                try:
                    if x.startswith('te'):
                        body=x[2:]
                        tn=body[:3]
                        slbl=x[-1]
                    elif x.startswith('t'):
                        body=x[1:]
                        tn=body[:3]
                        slbl=x[-1]
                    else:
                        return None
                    verts=tn
                    # touchpoint label slbl is opposite vertex; foot line = the other two vertices of the triangle
                    if slbl in verts:
                        others=verts.replace(slbl,'')
                        return others
                except Exception:
                    return None
                return None
            for x in tri:
                fl=footline_endpoints(x)
                if fl:
                    others=[y for y in tri if y!=x]
                    # both other points exactly on the foot line across quads?
                    P1key,P2key=fl[0],fl[1]
                    # foot line vertices are triangle vertices like 'PAB' letters: map to object names P,A,B,E,F
                    def pt_of(ch):
                        return ch if ch in arr else None
                    if pt_of(P1key) and pt_of(P2key):
                        L1=arr[pt_of(P1key)];L2=arr[pt_of(P2key)]
                        onboth=True
                        for y in others:
                            if y not in arr: onboth=False;break
                            devv=collv_batch(L1,L2,arr[y])
                            if (devv<1e-9).mean()<0.95: onboth=False;break
                        if onboth: art=True;break
            if art: continue
            hits.append(('coll',tuple(sorted(tri)),float(frac[k]),float(dev[:,k].max())))
print('coll candidates:',len(hits))
seen=set();uh=[]
for h in hits:
    if h[1] in seen: continue
    seen.add(h[1]);uh.append(h)
print('unique:',len(uh))
for h in sorted(uh,key=lambda x:-x[2])[:30]: print('  ',h)
pickle.dump(uh,open('backward2_coll.pkl','wb'))
print('elapsed',time.time()-t0)
