import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from bwcore import build5, randquads, ccen
rng=np.random.RandomState(7)
quads=randquads(rng,40)
# pick a visually balanced quad
best=None
for q in quads:
    A,B,C,D=q
    V=build5(*q)
    ok=True
    for k in ['cvABtOm','cvCDtOm','tPAB_P','tPCD_P','cvAB','cvCD']:
        if k not in V or V[k] is None: ok=False
    E,F,P,Q=V['E'],V['F'],V['P'],V['Q']
    if not ok: continue
    if max(np.abs(E))>8 or max(np.abs(F))>8: continue
    if np.linalg.norm(E-F)<1: continue
    # require balanced arcs
    angs=np.sort(np.arctan2([p[1] for p in q],[p[0] for p in q]))
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.75 or max(gaps)>2.6: continue
    # E reasonably placed
    if np.linalg.norm(E)>4.5: continue
    best=(q,V);break
q,V=best
A,B,C,D=q
E,F,P,Q=V['E'],V['F'],V['P'],V['Q']
T1,T2=V['tPAB_P'],V['tPCD_P']
X1,X2=V['cvABtOm'],V['cvCDtOm']
cv1,cv2=V['cvAB'],V['cvCD']
I1,I2=V['iPAB'],V['iPCD']
U1,V1=V['cvABtAC'],V['cvABtBD']
U2,V2=V['cvCDtAC'],V['cvCDtBD']
r1=np.linalg.norm(cv1-X1);r2=np.linalg.norm(cv2-X2)
fig,ax=plt.subplots(figsize=(10,10))
# Omega
th=np.linspace(0,2*np.pi,200)
ax.plot(np.cos(th),np.sin(th),'k-',lw=1.2)
def ext_line(p1,p2,scale=30):
    d=p2-p1
    return p1-d*scale,p2+d*scale
def pline(p1,p2,st='--',c='gray',lw=0.8):
    a,b=ext_line(p1,p2)
    ax.plot([a[0],b[0]],[a[1],b[1]],st,color=c,lw=lw,zorder=1)
# quad sides and diagonals
for p1,p2 in [(A,B),(B,C),(C,D),(D,A)]:
    ax.plot([p1[0],p2[0]],[p1[1],p2[1]],'k-',lw=1.4,zorder=3)
pline(A,C,c='steelblue');pline(B,D,c='steelblue')
pline(A,B,c='gray');pline(C,D,c='gray')
# curvi circles
for cv,r in [(cv1,r1),(cv2,r2)]:
    circ=plt.Circle(cv,r,fill=False,color='crimson',lw=1.2,zorder=2)
    ax.add_patch(circ)
# incircles PAB, PCD (small)
for I,T in [(I1,T1),(I2,T2)]:
    rr=np.linalg.norm(I-T)
    circ=plt.Circle(I,rr,fill=False,color='seagreen',lw=1.0,zorder=2)
    ax.add_patch(circ)
# 6pt circle
cc=ccen(E,Q,T1)
rr=np.linalg.norm(E-cc)
circ=plt.Circle(cc,rr,fill=False,color='darkorange',lw=1.6,zorder=2)
ax.add_patch(circ)
# line X1X2F
pline(X1,X2,c='purple',lw=1.4)
def lab(pt,name,dx=0.06,dy=0.06,c='k',fs=13):
    ax.plot([pt[0]],[pt[1]],'o',ms=4,color=c,zorder=5)
    ax.text(pt[0]+dx,pt[1]+dy,name,fontsize=fs,color=c,zorder=6)
for pt,nm in [(A,'A'),(B,'B'),(C,'C'),(D,'D')]:
    lab(pt,nm)
lab(E,'E',c='darkorange');lab(T1,'T1',dx=0.10,dy=0.02,c='seagreen');lab(T2,'T2',dx=0.10,dy=0.02,c='seagreen')
lab(X1,'X1',dx=-0.14,dy=0.08,c='crimson');lab(X2,'X2',dx=0.08,dy=-0.14,c='crimson')
lab(F,'F',c='purple')
lab(P,'P',c='steelblue',fs=11)
ax.set_aspect('equal')
allx=np.array([A,B,C,D,E,F,X1,X2])
pad=1.2
ax.set_xlim(min(allx[:,0])-pad,max(allx[:,0])+pad)
ax.set_ylim(min(allx[:,1])-pad,max(allx[:,1])+pad)
ax.axis('off')
plt.tight_layout()
plt.savefig('mix1_figure.png',dpi=160,bbox_inches='tight')
print('saved mix1_figure.png')
# print coordinates for reference
for nm,pt in [('A',A),('B',B),('C',C),('D',D),('E',E),('F',F),('P',P),('Q',Q),('X1',X1),('X2',X2),('T1',T1),('T2',T2)]:
    print(nm,np.round(pt,3))
