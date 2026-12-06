import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
from bwcore import build5, randquads, ccen
def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-12: return 0.0
    return abs(np.cross(v1,v2))/nv
rng=np.random.RandomState(7)
quads=randquads(rng,3)
for q in quads[:2]:
    A,B,C,D=q
    V=build5(*q)
    print('---')
    # chord-of-contact mixtilinear: touchpoints on AC, BD collinear with incenter iPAB?
    print('coll cvABtAC, cvABtBD, iPAB:',collv(V['cvABtAC'],V['cvABtBD'],V['iPAB']))
    # hit iii probes: circle A X tAC iPAB — check if center trivial / X on circle through A tangent?
    # is iPAB the midpoint of the touchpoint chord?
    mid=(V['cvABtAC']+V['cvABtBD'])/2
    print('iPAB vs midpoint of touchpoints:',np.linalg.norm(V['iPAB']-mid))
    # does circle through A,X,tAC,iPAB have center on some notable line?
    cc=ccen(A,V['cvABtOm'],V['cvABtAC'])
    r=np.linalg.norm(A-cc)
    print('iPAB on circle(A,X,tAC):',abs(np.linalg.norm(V['iPAB']-cc)-r))
    # check hit iii variant independency: is it because circle tangent to AC at tAC?
    # tangent-to-circle at touchpoint: center lies on perpendicular to AC through tAC. check
    v=cc-V['cvABtAC']
    ac=C-A;ac=ac/np.linalg.norm(ac)
    print('center-to-tAC perpendicular AC? cos:',abs(np.dot(v,ac))/np.linalg.norm(v))
