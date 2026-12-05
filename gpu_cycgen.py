# NON-cyclic quadrilateral conditional scanner probe: do nontrivial conditional incidences exist there?
# quadrilaterals parametrized by side lengths+angle or by vertex coords with pinned A,B
# simplest: pin A=(0,0),B=(1,0); C,D free in upper half-plane order => 4 dof, conditions scalar => 3-dim families
exec(open("inversion.py").read().split("if False")[0])
import numpy as np
def mkquad_gen(params):
    # params: (cx,cy,dx,dy)
    cx,cy,dx,dy=params
    return [np.array([0.0,0.0]),np.array([1.0,0.0]),np.array([cx,cy]),np.array([dx,dy])]
def convex_ok(pts):
    # check strict convexity CCW
    cr=[]
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4];c=pts[(i+2)%4]
        cr.append(np.cross(b-a,c-b))
    return all(x>1e-9 for x in cr)
# quick probe: orthodiagonal general quads — solve AC perp BD, scan incidences
rng=np.random.RandomState(0)
nsol=0
hits=0
for trial in range(400):
    cx,cy=1.2+rng.rand()*0.8,0.4+rng.rand()*0.8
    dx,dy=0.2+rng.rand()*0.6,0.5+rng.rand()*0.8
    p=np.array([cx,cy,dx,dy])
    def resid(p):
        A,B,C,D=mkquad_gen(p)
        return np.dot(C-A,D-B)
    for it in range(60):
        v=resid(p)
        if abs(v)<1e-13: break
        h=1e-6;J=[]
        for i in range(4):
            p2=p.copy();p2[i]+=h
            J.append((resid(p2)-v)/h)
        J=np.array(J)
        if np.linalg.norm(J)<1e-12: break
        p=p-v*J/(J@J)
    if abs(resid(p))<1e-11:
        pts=mkquad_gen(p)
        if convex_ok(pts):
            nsol+=1
            A,B,C,D=pts
            E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
            # test: in orthodiagonal quads, are midpoints of sides concyclic with G? (classical: yes for orthodiag! the 8-point circle)
            mids=[(A+B)/2,(B+C)/2,(C+D)/2,(D+A)/2]
            cc=circumcenter(mids[0],mids[1],mids[2])
            rad=np.linalg.norm(mids[0]-cc)
            d4=abs(np.linalg.norm(mids[3]-cc)-rad)
            if d4<1e-9: hits+=1
print('orthodiagonal general quads:',nsol,'solutions; 4 side-midpoints concyclic hits:',hits,'(positive control — 8pt circle classical)')
