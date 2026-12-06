import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
from bwcore import build5, randquads, ccen, lineX
def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-12: return 0.0
    return abs(np.cross(v1,v2))/nv
rng=np.random.RandomState(7)
quads=randquads(rng,4)
for q in quads[:2]:
    A,B,C,D=q
    V=build5(*q)
    print('--- quad')
    abmid=(A+B)/2;abmid=abmid/np.linalg.norm(abmid)
    print('coll cvABtOm, abmid, P:',collv(V['cvABtOm'],abmid,V['P']))
    print('coll cvABtOm, abmid, iPAB:',collv(V['cvABtOm'],abmid,V['iPAB']))
    print('coll cvAB center, abmid, O:',collv(V['cvAB'],abmid,V['O']))
    qc=complex(V['Q'][0],V['Q'][1])
    def cz(p): return complex(p[0],p[1])
    s1=(cz(D)-qc)/(cz(A)-qc)
    T1=V['tPAB_P']
    imT1=qc+s1*(cz(T1)-qc)
    for tgt in ['cvABtOm','cvCDtOm','tPCD_P']:
        if tgt in V: print('spiral image tPAB_P vs',tgt,'dev:',abs(imT1-cz(V[tgt])))
    cc=ccen(V['E'],V['Q'],T1)
    r=np.linalg.norm(V['E']-cc)
    print('cvABtOm on circle(E,Q,tPAB_P):',abs(np.linalg.norm(V['cvABtOm']-cc)-r))
    print('coll A, iPAB, cvAB:',collv(A,V['iPAB'],V['cvAB']))
    print('coll A, iPAB, cvABtOm:',collv(A,V['iPAB'],V['cvABtOm']))
    print('coll cvABtOm, iPAB, iPCD:',collv(V['cvABtOm'],V['iPAB'],V['iPCD']))
