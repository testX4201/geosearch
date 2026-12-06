"""Backward-invention scan: cyclic quad + subtriangle incircles + Miquel world.
Hidden-config couplings: incircle centers/touchpoints of triangles PAB,PBC,PCD,PDA,EBC,EAD,FAB,FCD
scanned against {Q,E,F,P,O} world for exact collinear/concyc incidences."""
import numpy as np, pickle, time, sys
from itertools import combinations

def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(d)<1e-13: return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return np.array([px,py])
def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def foot(P,X,Y):
    v=Y-X;n2=v@v
    if n2<1e-15: return None
    return X+np.dot(P-X,v)/n2*v
def ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return np.array([ux,uy])
def invInCircle(P,r=1.0):
    d2=P@P
    if d2<1e-13: return None
    return P*r*r/d2

def build(A,B,C,D):
    V={'A':A,'B':B,'C':C,'D':D,'O':np.array([0.0,0.0])}
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);P=lineX(A,C,B,D)
    V['E'],V['F'],V['P']=E,F,P
    V['Q']=invInCircle(P) if P is not None else None
    # subtriangle incircles: centers + touchpoints on each side line
    tris={'PAB':('P','A','B'),'PBC':('P','B','C'),'PCD':('P','C','D'),'PDA':('P','D','A'),
          'EBC':('E','B','C'),'EAD':('E','A','D'),'FAB':('F','A','B'),'FCD':('F','C','D')}
    for tn,(x,y,z) in tris.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None or Y is None or Z is None: continue
        ic=incenter(X,Y,Z)
        V['i'+tn]=ic
        # touchpoints: foot of ic onto the three side lines; label by opposite vertex role
        for lbl,(P1,P2) in ((x,(Y,Z)),(y,(X,Z)),(z,(X,Y))):
            fp=foot(ic,P1,P2)
            if fp is not None:
                V['t%s_%s'%(tn,lbl)]=fp
    return V

def randquads(rng,n):
    out=[]
    while len(out)<n:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        out.append([np.array([np.cos(a),np.sin(a)]) for a in angs])
    return out

def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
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

t0=time.time()
rng=np.random.RandomState(7)
NQ=24
quads=randquads(rng,NQ)
Vs=[]
for q in quads:
    V=build(*q)
    Vs.append(V)
# aligned objects
keys=[k for k in Vs[0] if all(k in V and V[k] is not None and np.all(np.isfinite(V[k])) for V in Vs)]
arr={k:np.array([V[k] for V in Vs]) for k in keys}
print('aligned objects:',len(keys),sorted(keys))
# world classification
def worldof(k):
    if k.startswith('i') or k.startswith('t'): return 'inc'
    if k in ('Q','E','F','P','O'): return 'proj'
    return 'seed'
incworld=[k for k in keys if worldof(k)=='inc']
projworld=[k for k in keys if worldof(k)=='proj']
# scan concyc: quads mixing incworld and projworld
hits=[]
n=len(keys)
kk=sorted(keys)
A=np.array([arr[k] for k in kk])  # (n, NQ, 2)
idx={k:i for i,k in enumerate(kk)}
isinc=np.array([worldof(k)=='inc' for k in kk])
isproj=np.array([worldof(k)=='proj' for k in kk])
# collinear triples first: require at least one inc + one proj
print('scanning collinear triples...')
for i in range(n):
    for j in range(i+1,n):
        if not ((isinc[i] or isinc[j])): continue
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
            wi=[worldof(x) for x in tri]
            if 'inc' not in wi or 'proj' not in wi: continue
            hits.append(('coll',tuple(sorted(tri)),float(frac[k]),float(dev[:,k].max())))
print('coll hits:',len(hits))
seen=set()
for h in hits:
    if h[1] in seen: continue
    seen.add(h[1])
    print('  ',h)
print('scanning concyc (inc-anchored)...')
incidx=[i for i in range(n) if isinc[i]]
chits=[]
for ii in incidx:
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
                wi=[worldof(x) for x in quad]
                if 'proj' not in wi: continue
                chits.append((float(fracs[ll]),tuple(sorted(quad)),float(dev[ll].max())))
seen=set();uc=[]
for f,nm,mx in chits:
    if nm in seen: continue
    seen.add(nm);uc.append((f,nm,mx))
print('concyc hits:',len(uc))
for f,nm,mx in sorted(uc,key=lambda x:-x[0])[:25]:
    print('  ',round(f,2),' '.join(nm),'%.0e'%mx)
pickle.dump({'coll':hits,'conc':uc},open('backward_hits.pkl','wb'))
print('elapsed',time.time()-t0)
