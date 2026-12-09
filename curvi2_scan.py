"""Curvilinear wedge circles tangent to hosts: second-layer tangency-point geometry."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from curvi_scan import solve_curvi, hosts

def tangpt(c1,r1,c2,r2):
    """tangency point of two tangent circles: on centerline at distance r1 from c1"""
    d=c2-c1;n=np.linalg.norm(d)
    if n<1e-12: return None
    return c1+r1*d/n

def main():
    rng=np.random.RandomState(23)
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
    hits=[]
    # mirror pair: curvilinear at B (tangent BA,BC) + at C (tangent CA,CB) for same host — symmetric pair
    # predicate: tangency points Ub,Vb of B-curvi with host, and Uc,Vc of C-curvi: test chord intersection on AI/AM etc.
    for hn in ('BIC','BHC','w9'):
        hc,hr=h0[hn]
        solsB=solve_curvi(B,A,C,hc,hr)  # tangent to BA,BC
        solsC=solve_curvi(C,A,B,hc,hr)  # tangent to CA,CB
        print(hn,'B-sols',len(solsB),'C-sols',len(solsC),flush=True)
    # simpler predicate first: tangency point of A-curvilinear with host lying on lines
    for hn in ('BIC','BHC','w9'):
        hc,hr=h0[hn]
        solsA=solve_curvi(A,B,C,hc,hr)
        for si,x in enumerate(solsA):
            cx,radi=x[:2],x[2]
            tp=tangpt(cx,radi,hc,hr)
            if tp is None: continue
            # where does tp lie? test on sides/cevians
            for nm,(u,v) in {'BC':(B,C),'AI':(A,p0['I']),'AH':(A,p0['H']),'OI':(p0['O'],p0['I']),'OH':(p0['O'],p0['H'])}.items():
                if coll3(tp,u,v)<1e-9:
                    print('TANGPT',hn,'sol%d on'%si,nm,flush=True)
            # is tp a pool point?
            for k in sorted(p0):
                if np.linalg.norm(tp-p0[k])<1e-8:
                    print('TANGPT',hn,'sol%d =='%si,k,flush=True)
