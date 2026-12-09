"""3-vertex-coupled curvilinear: wedge circles tangent to two sides + host circle, at all 3 vertices.
Tests: concyc/collinear tangency points, Apollonius coupling, arbitrary-gamma control."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from curvi_scan import solve_curvi, hosts

def tangpt_outside(c1,r1,c2,r2):
    """tangency point of internally tangent circles (c2,r2) host containing (c1,r1)"""
    d=c1-c2;n=np.linalg.norm(d)
    if n<1e-12: return None
    return c2+r2*d/n

def main():
    rng=np.random.RandomState(41)
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<200:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        hh=hosts(p,*q)
        if len(hh)<3: continue
        worlds.append((q,p,hh))
    print('worlds:',len(worlds),flush=True)
    q0,p0,h0=worlds[0]
    A,B,C=q0
    # for each host: wedge circles at A,B,C tangent internally to host; collect tangency points
    for hn in ('BIC','BHC','w9'):
        hc,hr=h0[hn]
        solsA=solve_curvi(A,B,C,hc,hr)
        solsB=solve_curvi(B,C,A,hc,hr)
        solsC=solve_curvi(C,A,B,hc,hr)
        print(hn,'sols A/B/C:',len(solsA),len(solsB),len(solsC),flush=True)
        # check: tangency points with host — concyclicity/collinearity across vertices
        # pick smallest-radius solution at each vertex (canonical curvilinear incircle)
        def picksmall(ss):
            if not ss: return None
            return min(ss,key=lambda x:x[2])
        xa,xb,xc=picksmall(solsA),picksmall(solsB),picksmall(solsC)
        if xa is None or xb is None or xc is None: continue
        ta=tangpt_outside(xa[:2],xa[2],hc,hr)
        tb=tangpt_outside(xb[:2],xb[2],hc,hr)
        tc=tangpt_outside(xc[:2],xc[2],hc,hr)
        print(hn,'tangpts on host — trivially concyclic (all on host), skip',flush=True)
        # instead: centers of the three curvilinear circles — collinearity/concyc with centers
        ca,cb,cc3=xa[:2],xb[:2],xc[:2]
        ra,rb,rc=xa[2],xb[2],xc[2]
        # are centers concyclic with host center?
        ctest=circle3(ca,cb,cc3)
        if ctest[0] is not None:
            if oncir(hc,ctest[0],ctest[1])<1e-9:
                print(hn,'centers concyclic with host center!',flush=True)
        # radical-type: tangency chords etc — report radii relations
        print(hn,'radii %.3f %.3f %.3f'%(ra,rb,rc),flush=True)
    print('done stage1',flush=True)

if __name__=='__main__':
    main()
