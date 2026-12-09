"""Pedal-perpendicularity coupled cyclic hexagons/pentagons — USA TST 2020/6 style backward-invention."""
import numpy as np
from itertools import combinations
from scipy.optimize import least_squares
from nc_hex import lineX, coll3, circle3, oncir, perp, para

def cyclic_P(gaps):
    th=np.concatenate([[0],np.cumsum(gaps[:-1])])
    return np.stack([np.cos(th),np.sin(th)],axis=1)

def pedal_resid_hex(gaps, off1=1, off2=1):
    """hexagon cyclic; lines through Pi perpendicular to P(i-off1)P(i+off2); measure concurrency defect."""
    P=cyclic_P(gaps)
    n=6
    lines=[]
    for i in range(n):
        a=P[(i-off1)%n];b=P[(i+off2)%n]
        d=b-a
        if np.linalg.norm(d)<1e-9: return None
        lines.append((P[i],d/np.linalg.norm(d)))  # store NORMAL (line is perpendicular to d)
    # least-squares concurrency: find point minimizing sum of squared distances to lines
    A=[];bb=[]
    for p,d in lines:
        nrm=d/np.linalg.norm(d)
        A.append(nrm);bb.append(nrm@p)
    A=np.array(A);bb=np.array(bb)
    sol,res,rk,sv=np.linalg.lstsq(A,bb,rcond=None)
    resids=np.abs(A@sol-bb)
    return resids,sol,P

def solve_pedal_hex(rng,off1=1,off2=1,active=None,tries=8):
    """find cyclic hexagon where the 6 pedal-perpendicularity lines concur (or a subset 'active')."""
    n=6
    if active is None: active=list(range(n))
    def f(g):
        r=pedal_resid_hex(g,off1,off2)
        if r is None: return np.ones(6)*10
        resids,sol,P=r
        return resids[active]*10  # weight
    for t in range(tries):
        g0=0.3+rng.rand(6)*0.8
        g0=g0/g0.sum()*2*np.pi
        sol=least_squares(f,g0,method='trf',max_nfev=400)
        g=sol.x
        if (g<0.05).any(): continue
        r=pedal_resid_hex(g,off1,off2)
        if r is None: continue
        resids,center,P=r
        if resids[active].max()<1e-10:
            return P,center,g
    return None,None,None
