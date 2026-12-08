"""Wedge circles tangent to two sides THROUGH classical center X; Apollonius circles through centers."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, foot
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from apol2_scan import apollonius

def wedge_through(V,U,W,X):
    """circles tangent to lines VU,VW passing through point X. Returns list of (center,r)."""
    # center on angle bisector at V: parametrize center = V + t*d, d = unit bisector direction
    u1=(U-V)/np.linalg.norm(U-V);u2=(W-V)/np.linalg.norm(W-V)
    # internal bisector
    d=u1+u2
    if np.linalg.norm(d)<1e-9: return []
    d=d/np.linalg.norm(d)
    # also external bisector
    e=u1-u2
    e=e/np.linalg.norm(e) if np.linalg.norm(e)>1e-9 else None
    sols=[]
    for dvec in [d]+([e] if e is not None else []):
        # center c = V + t dvec; radius = distance to line VU = |t sin(theta)| where theta angle between dvec and VU
        sinth=abs(np.cross(dvec,u1))
        if sinth<1e-9: continue
        # |c - X|^2 = r^2 = (t sinth)^2 ; c = V + t dvec
        # |V + t dvec - X|^2 = t^2 sinth^2
        diff=V-X
        # (diff + t dvec).(diff + t dvec) - t^2 sinth^2 = 0
        aa=dvec@dvec - sinth*sinth
        bb=2*(diff@dvec)
        ccq=diff@diff
        disc=bb*bb-4*aa*ccq
        if disc<0: continue
        for t in ((-bb+np.sqrt(disc))/(2*aa),(-bb-np.sqrt(disc))/(2*aa)):
            r=abs(t*sinth)
            if r<1e-4 or r>50: continue
            c=V+t*dvec
            sols.append((c,r))
    # dedupe
    out=[]
    for s in sols:
        if not any(np.linalg.norm(s[0]-t[0])<1e-8 and abs(s[1]-t[1])<1e-8 for t in out):
            out.append(s)
    return out

def main():
    rng=np.random.RandomState(3)
    centers_drv=['H','O','G','K','N','I']
    centers_test=['I','O','H','G','N','K']
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<150:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        worlds.append((q,p))
    print('worlds:',len(worlds),flush=True)
    hits=[]
    for Xn in centers_drv:
        for pick in range(4):  # solution branch index combos simplified: use branch 0 for all
            # world0 first
            q0,p0=worlds[0]
            A,B,C=q0
            if Xn not in p0: continue
            wa=wedge_through(A,B,C,p0[Xn])
            wb=wedge_through(B,C,A,p0[Xn])
            wc=wedge_through(C,A,B,p0[Xn])
            if not wa or not wb or not wc: continue
            # iterate over branch combinations (limited)
            for ia in range(min(2,len(wa))):
                for ib in range(min(2,len(wb))):
                    for ic in range(min(2,len(wc))):
                        c1,r1=wa[ia];c2,r2=wb[ib];c3,r3=wc[ic]
                        sols=apollonius(c1,r1,c2,r2,c3,r3)
                        if not sols: continue
                        for cc,rr,sgn in sols:
                            for cn in centers_test:
                                if cn not in p0 or cn==Xn: continue
                                if abs(np.linalg.norm(p0[cn]-cc)-rr)<1e-7:
                                    # confirm across worlds with same branch indices
                                    ok=True
                                    for q,p in worlds[1:]:
                                        if Xn not in p or cn not in p: ok=False;break
                                        A2,B2,C2=q
                                        wa2=wedge_through(A2,B2,C2,p[Xn])
                                        wb2=wedge_through(B2,C2,A2,p[Xn])
                                        wc2=wedge_through(C2,A2,B2,p[Xn])
                                        if len(wa2)<=ia or len(wb2)<=ib or len(wc2)<=ic: ok=False;break
                                        c1w,r1w=wa2[ia];c2w,r2w=wb2[ib];c3w,r3w=wc2[ic]
                                        sw=apollonius(c1w,r1w,c2w,r2w,c3w,r3w)
                                        match=[t for t in sw if t[2]==sgn]
                                        if not any(abs(np.linalg.norm(p[cn]-t[0])-t[1])<1e-5 for t in match): ok=False;break
                                    if ok:
                                        key=(Xn,(ia,ib,ic),sgn,cn)
                                        print('APOL driver',Xn,'branches',(ia,ib,ic),'signs',sgn,'through',cn,flush=True)
                                        hits.append(key)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
