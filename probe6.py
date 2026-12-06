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
    T1=V['tPAB_P'];T2=V['tPCD_P']
    cc=ccen(V['E'],V['Q'],T1)
    r=np.linalg.norm(V['E']-cc)
    X=V['cvABtOm']
    # tangency to Omega at X? center-line O-cc-X collinear?
    print('O, cc(circle), X collinear:',collv(np.array([0.0,0.0]),cc,X))
    # radius vs distance: internal tangency means |cc| = r - 1 hmm wait Omega radius 1: internal tangency: dist(O,cc) = |r - 1| or r+1 external
    print('|cc|, r, |cc|-(r-1), |cc|-(1-r):',np.linalg.norm(cc),r,np.linalg.norm(cc)-(r-1) if r>1 else '-',np.linalg.norm(cc)-(1-r))
    # is X the second intersection of line OP or OQ with the circle? or line through notable points
    # probe: is X collinear with T1,T2?
    print('coll X,T1,T2:',collv(X,T1,T2))
    # is X collinear with arc midpoints or P?
    abmid=(A+B)/2;abmid=abmid/np.linalg.norm(abmid)
    print('coll X, abmid, T1:',collv(X,abmid,T1))
    print('coll X, abmid, T2:',collv(X,abmid,T2))
    # KEY classical candidate: X,P arc midpoints mixtilinear-style: line from tangency point through incenter?
    # in mixtilinear incircle: tangency point, incenter, arc midpoint collinear. here curvilinear 'incircle' of wedge:
    print('coll X, iPAB, midAB-opp:',collv(X,V['iPAB'],-abmid))
    # what about tangent lines at X: tangent to Omega at X parallel to AB? (mixtilinear property)
    # tangent dir at X is perpendicular to OX; is it parallel to T1T2 or AB?
    ox=X/np.linalg.norm(X)
    tdir=np.array([-ox[1],ox[0]])
    abdir=(B-A)/np.linalg.norm(B-A)
    print('tangent at X parallel AB? cos:',abs(np.dot(tdir,abdir)))
    t12=T2-T1;t12=t12/np.linalg.norm(t12)
    print('tangent at X parallel T1T2? cos:',abs(np.dot(tdir,t12)))
