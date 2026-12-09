"""Apollonius circles of (excircle/incircle, muB, muC) tested for tangency to hosts."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from mixt import solve_mixt, pick_mixtincircle
from apol2_scan import apollonius
from curvi_scan import hosts

def mixt_at(V,U,W):
    sols=solve_mixt(V,U,W)
    best=pick_mixtincircle(sols,V,U,W)
    if best is None: return None
    return (best[:2],best[2])

def tangency(c1,r1,c2,r2):
    d=np.linalg.norm(c1-c2)
    return min(abs(d-(r1+r2)),abs(d-abs(r1-r2)))/max(r1,r2,1e-9)

def main():
    rng=np.random.RandomState(29)
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<200:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        hh=hosts(p,*q)
        if len(hh)<3: continue
        mB=mixt_at(q[1],q[2],q[0])  # B-mixtilinear: tangent to BA,BC hmm careful order: wedge at B tangent to lines BC,BA
        mC=mixt_at(q[2],q[0],q[1])
        if mB is None or mC is None: continue
        worlds.append((q,p,hh,mB,mC))
    print('worlds:',len(worlds),flush=True)
    if len(worlds)<3: return
    q0,p0,h0,mB0,mC0=worlds[0]
    # incircle/excircle data: need center+radius. incircle center I radius r; excenter Ia radius ra
    # compute radii: distance from I to BC
    def inrad(A,B,C,I):
        v=C-B;n=np.linalg.norm(v);v=v/n
        return abs(np.cross(np.array([-v[1],v[0]]),I-B))
    A,B,C=q0
    rI=inrad(A,B,C,p0['I'])
    rIa=inrad(A,B,C,p0['Ia']) if 'Ia' in p0 else None
    print('incircle r %.3f excircle ra %s'%(rI,rIa),flush=True)
    base_circles={'inc':(p0['I'],rI)}
    if 'Ia' in p0 and rIa: base_circles['excA']=(p0['Ia'],rIa)
    hits=[]
    for bn,(bc,br) in base_circles.items():
        sols=apollonius(bc,br,mB0[0],mB0[1],mC0[0],mC0[1])
        print(bn,'apollonius solutions:',len(sols),flush=True)
        for si,(cc,rr,sgn) in enumerate(sols):
            # test tangency to hosts
            for hn in ('BIC','BHC','w9'):
                hc,hr=h0[hn]
                if tangency(cc,rr,hc,hr)<3e-5:
                    # confirm across worlds with same sign combo
                    ok=True
                    for q,p,hh,mB,mC in worlds[1:]:
                        rI2=inrad(q[0],q[1],q[2],p['I'])
                        b2=(p['I'],rI2) if bn=='inc' else (p['Ia'],inrad(q[0],q[1],q[2],p['Ia']))
                        sw=apollonius(b2[0],b2[1],mB[0],mB[1],mC[0],mC[1])
                        match=[t for t in sw if t[2]==sgn]
                        if not match: ok=False;break
                        hcw,hrw=hh[hn]
                        if not any(tangency(t[0],t[1],hcw,hrw)<1e-5 for t in match): ok=False;break
                    if ok:
                        hits.append((bn,si,sgn,hn))
                        print('APOL-TANGENT',bn,'sol',si,'signs',sgn,'tangent to',hn,flush=True)
            # test passing through centers
            for cn in ('I','O','H','N','K','G','Fa','Fe'):
                if cn in p0 and abs(np.linalg.norm(p0[cn]-cc)-rr)/rr<1e-6:
                    print('APOL-THROUGH',bn,'sol',si,'passes through',cn,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
