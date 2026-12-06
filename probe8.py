import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
from bwcore import build5, randquads, ccen, lineX, incenter, foot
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
    print('---')
    E,F,P,Q,O=V['E'],V['F'],V['P'],V['Q'],V['O']
    X1,X2=V['cvABtOm'],V['cvCDtOm']
    T1,T2=V['tPAB_P'],V['tPCD_P']
    cc=ccen(E,Q,T1)
    r=np.linalg.norm(E-cc)
    print('6pt circle center cc, radius %.3f'%r)
    # center coincidences/collinearities
    print('coll cc, E, F:',collv(cc,E,F),' coll cc, P, O:',collv(cc,P,O),' coll cc, O, Q:',collv(cc,O,Q))
    # is center on radical axis or notable lines: check cc on line X1X2 (=line through F)
    print('coll cc, X1, X2:',collv(cc,X1,X2))
    # does circle pass through other notable points? anticenter? orthocenters?
    for nm,pt in [('O',O),('P',P),('F',F)]:
        print('  ',nm,'on circle:',abs(np.linalg.norm(pt-cc)-r))
    # additional: touchpoints U,V of omegas on AC/BD
    for nm in ['cvABtAC','cvABtBD','cvCDtAC','cvCDtBD']:
        pt=V[nm]
        print('  ',nm,'on circle:',abs(np.linalg.norm(pt-cc)-r))
    # incenters?
    for nm in ['iPAB','iPCD','cvAB','cvCD']:
        pt=V[nm]
        print('  ',nm,'on circle:',abs(np.linalg.norm(pt-cc)-r))
    # line X1X2 (=XF line) — does it pass through additional notable: already know F. check E? O?
    print('coll X1,X2,O:',collv(X1,X2,O),' coll X1,X2,E:',collv(X1,X2,E))
    # lines T1T2 — pass through notable?
    print('coll T1,T2,P:',collv(T1,T2,P),' coll T1,T2,E:',collv(T1,T2,E),' coll T1,T2,F:',collv(T1,T2,F),'coll T1,T2,Q:',collv(T1,T2,Q))
    # intersection of X1X2 with T1T2 on circle?
    Z=lineX(X1,X2,T1,T2)
    if Z is not None:
        print('intersect X1X2 x T1T2 on circle:',abs(np.linalg.norm(Z-cc)-r),' on Omega:',abs(np.linalg.norm(Z)-1))
    # X1T1 x X2T2 intersection notable?
    Z2=lineX(X1,T1,X2,T2)
    if Z2 is not None:
        print('X1T1 x X2T2 on circle:',abs(np.linalg.norm(Z2-cc)-r),'on Omega:',abs(np.linalg.norm(Z2)-1))
        print('  coll Z2,P,E:',collv(Z2,P,E),' coll Z2,F,E:',collv(Z2,F,E),' coll Z2,P,F:',collv(Z2,P,F),'coll Z2,O,P:',collv(Z2,O,P))
    # X1T2 x X2T1
    Z3=lineX(X1,T2,X2,T1)
    if Z3 is not None:
        print('X1T2 x X2T1 on circle:',abs(np.linalg.norm(Z3-cc)-r),'on Omega:',abs(np.linalg.norm(Z3)-1))
        print('  coll Z3,P,E:',collv(Z3,P,E),' coll Z3,F,Q:',collv(Z3,F,Q),' coll Z3,P,F:',collv(Z3,P,F),' coll Z3,P,Q:',collv(Z3,P,Q))
