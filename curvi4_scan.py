"""3-vertex curvilinear Apollonius couplings: tangent circles of the curvilinear triple."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from curvi_scan import solve_curvi, hosts
from apol5_scan import apollonius_all

def tangency(c1,r1,c2,r2):
    d=np.linalg.norm(c1-c2)
    return min(abs(d-(r1+r2)),abs(d-abs(r1-r2)))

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
    hits=[]
    for hn in ('BIC','BHC','w9'):
        hc,hr=h0[hn]
        def build3(hcx,hrx,qq):
            AA,BB,CC=qq
            sa=solve_curvi(AA,BB,CC,hcx,hrx)
            sb=solve_curvi(BB,CC,AA,hcx,hrx)
            sc=solve_curvi(CC,AA,BB,hcx,hrx)
            if not sa or not sb or not sc: return None
            pick=lambda ss:min(ss,key=lambda x:x[2])
            return (pick(sa),pick(sb),pick(sc))
        t3=build3(hc,hr,q0)
        if t3 is None: continue
        (xa,xb,xc)=t3
        sols=apollonius_all(xa[:2],xa[2],xb[:2],xb[2],xc[:2],xc[2])
        print(hn,'apollonius solutions:',len(sols),flush=True)
        for si,(cc,rr,sgn) in enumerate(sols):
            # through centers?
            for cn in ('I','O','H','N','K','G','Fe','Fa'):
                if cn not in p0: continue
                if abs(np.linalg.norm(p0[cn]-cc)-rr)/max(rr,1e-9)<3e-6:
                    # confirm across worlds
                    ok=True
                    for q,p,hh in worlds[1:]:
                        if hn not in hh: ok=False;break
                        t3w=build3(hh[hn][0],hh[hn][1],q)
                        if t3w is None: ok=False;break
                        (xw,yw,zw)=t3w
                        sw=apollonius_all(xw[:2],xw[2],yw[:2],yw[2],zw[:2],zw[2])
                        match=[t for t in sw if t[2]==sgn]
                        if cn not in p or not any(abs(np.linalg.norm(p[cn]-t[0])-t[1])/max(t[1],1e-9)<1e-4 for t in match):
                            ok=False;break
                    if ok:
                        hits.append((hn,sgn,cn))
                        print('THROUGH',hn,'signs',sgn,'passes through',cn,flush=True)
            # tangent to Omega (circumcircle unit)?
            if tangency(cc,rr,np.array([0.,0.]),1.0)<1e-5:
                print('TANGENT-OMEGA',hn,'signs',sgn,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
