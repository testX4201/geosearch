"""Tangential-polygon coupled-condition mining."""
import numpy as np
from itertools import combinations
from scipy.optimize import least_squares
from nc_hex import lineX, coll3, circle3, oncir, perp, para

def tangential_poly(phis):
    n=len(phis)
    P=[]
    for i in range(n):
        p1=phis[i];p2=phis[(i+1)%n]
        A=np.array([[np.cos(p1),np.sin(p1)],[np.cos(p2),np.sin(p2)]])
        if abs(np.linalg.det(A))<1e-9: return None
        P.append(np.linalg.solve(A,np.ones(2)))
    return np.array(P)

def resid_tang(phis,n,conds):
    P=tangential_poly(phis)
    if P is None: return np.ones(len(conds))*100
    V='ABCDEF'[:n]
    r=[]
    for c in conds:
        if c[0]=='eq':
            a,b,c1,d=V.index(c[1][0]),V.index(c[1][1]),V.index(c[2][0]),V.index(c[2][1])
            r.append((P[a]-P[b])@(P[a]-P[b])-(P[c1]-P[d])@(P[c1]-P[d]))
        else:
            v1=P[V.index(c[1][0])]-P[V.index(c[1][1])]
            v2=P[V.index(c[2][0])]-P[V.index(c[2][1])]
            if np.linalg.norm(v1)<1e-6 or np.linalg.norm(v2)<1e-6: return np.ones(len(conds))*100
            if c[0]=='para': r.append(np.cross(v1,v2)/np.linalg.norm(v1)/np.linalg.norm(v2)*3)
            else: r.append((v1@v2)/np.linalg.norm(v1)/np.linalg.norm(v2)*3)
    return np.array(r)

def solve_tang(n,conds,rng,tries=20):
    for t in range(tries):
        ph0=np.sort(rng.rand(n)*2*np.pi)
        gaps=np.diff(np.concatenate([ph0,[ph0[0]+2*np.pi]]))
        if gaps.min()<0.25 or gaps.max()>np.pi*0.95: continue
        sol=least_squares(lambda z: resid_tang(z,n,conds),ph0,method='trf',max_nfev=300)
        P=tangential_poly(sol.x)
        if P is None: continue
        if np.abs(resid_tang(sol.x,n,conds)).max()<1e-8:
            # validity: gaps positive, polygon non-self-intersecting-ish, distinct verts
            ph=np.sort(sol.x%(2*np.pi))
            gaps=np.diff(np.concatenate([ph,[ph[0]+2*np.pi]]))
            if gaps.min()<0.15: continue
            if min(np.linalg.norm(P[i]-P[j]) for i in range(n) for j in range(i+1,n))<0.1: continue
            if np.linalg.norm(P).max()>60: continue
            return P
    return None
