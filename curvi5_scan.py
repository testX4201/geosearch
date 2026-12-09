"""Second-layer curvilinear geometry: tangent lines at curvilinear-host tangency points,
chord intersections, tested for concurrency on classical lines. Host-coincidence filtered."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from curvi_scan import solve_curvi, hosts

def tangpt_host(hc,hr,cc,rr):
    d=cc-hc;n=np.linalg.norm(d)
    if n<1e-12: return None
    return hc+hr*d/n

def tangent_line_at(hc,pt):
    """tangent line to host circle at point pt: perpendicular to radius — return direction"""
    rad=pt-hc
    return np.array([-rad[1],rad[0]])

def build3(hcx,hrx,qq):
    AA,BB,CC=qq
    sa=solve_curvi(AA,BB,CC,hcx,hrx)
    sb=solve_curvi(BB,CC,AA,hcx,hrx)
    sc=solve_curvi(CC,AA,BB,hcx,hrx)
    if not sa or not sb or not sc: return None
    pick=lambda ss:min(ss,key=lambda x:x[2])
    return (pick(sa),pick(sb),pick(sc))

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
        t3=build3(hc,hr,q0)
        if t3 is None: continue
        xa,xb,xc=t3
        # tangency points of each curvilinear with host
        ta=tangpt_host(hc,hr,xa[:2],xa[2])
        tb=tangpt_host(hc,hr,xb[:2],xb[2])
        tc=tangpt_host(hc,hr,xc[:2],xc[2])
        if any(t is None for t in (ta,tb,tc)): continue
        # test: tangent lines at ta,tb,tc — pairwise intersections collinear/concurrent with centers
        dla=tangent_line_at(hc,ta);dlb=tangent_line_at(hc,tb);dlc=tangent_line_at(hc,tc)
        # intersection of tangent lines at ta,tb
        Xab=lineX(ta,ta+dla,tb,tb+dlb)
        Xac=lineX(ta,ta+dla,tc,tc+dlc)
        Xbc=lineX(tb,tb+dlb,tc,tc+dlc)
        if Xab is not None:
            for nm,(u,v) in {'AI':(A,p0['I']),'AH':(A,p0['H']),'OH':(p0['O'],p0['H']),'OI':(p0['O'],p0['I']),'BC':(B,C)}.items():
                for xn,xx in (('Xab',Xab),('Xac',Xac),('Xbc',Xbc)):
                    if xx is not None and coll3(xx,u,v)<1e-8:
                        # confirm across worlds
                        ok=True
                        for q,p,hh in worlds[1:]:
                            if hn not in hh: ok=False;break
                            t3w=build3(hh[hn][0],hh[hn][1],q)
                            if t3w is None: ok=False;break
                            xaw,xbw,xcw=t3w
                            taw=tangpt_host(hh[hn][0],hh[hn][1],xaw[:2],xaw[2])
                            tbw=tangpt_host(hh[hn][0],hh[hn][1],xbw[:2],xbw[2])
                            tcw=tangpt_host(hh[hn][0],hh[hn][1],xcw[:2],xcw[2])
                            if any(t is None for t in (taw,tbw,tcw)): ok=False;break
                            dlaw=tangent_line_at(hh[hn][0],taw);dlbw=tangent_line_at(hh[hn][0],tbw);dlcw=tangent_line_at(hh[hn][0],tcw)
                            xw=None
                            if xn=='Xab': xw=lineX(taw,taw+dlaw,tbw,tbw+dlbw)
                            if xn=='Xac': xw=lineX(taw,taw+dlaw,tcw,tcw+dlcw)
                            if xn=='Xbc': xw=lineX(tbw,tbw+dlbw,tcw,tcw+dlcw)
                            if xw is None: ok=False;break
                            uu,vv=None,None
                            if nm=='AI': uu,vv=q[0],p['I']
                            elif nm=='AH': uu,vv=q[0],p['H']
                            elif nm=='OH': uu,vv=p['O'],p['H']
                            elif nm=='OI': uu,vv=p['O'],p['I']
                            elif nm=='BC': uu,vv=q[1],q[2]
                            if coll3(xw,uu,vv)>1e-7: ok=False;break
                        if ok:
                            hits.append((hn,xn,nm))
                            print('TANLINE',hn,xn,'on',nm,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
