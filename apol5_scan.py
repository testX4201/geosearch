"""3-vertex-coupled Apollonius: circles tangent to (muA,muB,muC) all three mixtilinears.
Test through-center + tangency to hosts, with arbitrary-circle-through-BC controls."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from mixt import solve_mixt, pick_mixtincircle
from curvi_scan import hosts

def mixt_at(V,U,W):
    sols=solve_mixt(V,U,W)
    best=pick_mixtincircle(sols,V,U,W)
    if best is None: return None
    return (best[:2],best[2])

def apollonius_all(c1,r1,c2,r2,c3,r3):
    """Exhaustive-ish: fine seed grid + all sign combos."""
    sols=[]
    ctr=(c1+c2+c3)/3
    seeds=[]
    for scale in (0.1,0.3,0.7,1.5,4.0,15.0):
        seeds.append(np.array([ctr[0],ctr[1],scale*(r1+r2+r3)/3]))
    seeds.append(np.array([0.,0.,1.0]))
    seeds.append(np.array([0.,0.,0.2]))
    for gx in (-1.5,-0.5,0.5,1.5):
        for gy in (-1.5,-0.5,0.5,1.5):
            for gr in (0.3,1.5):
                seeds.append(np.array([gx,gy,gr]))
    # seeds near each circle center region
    for cc,rr in ((c1,r1),(c2,r2),(c3,r3)):
        seeds.append(np.array([cc[0],cc[1],rr]))
    def mk(s1,s2,s3):
        def resid(x):
            c=x[:2];r=x[2]
            return np.array([np.linalg.norm(c-c1)-(r+s1*r1),
                             np.linalg.norm(c-c2)-(r+s2*r2),
                             np.linalg.norm(c-c3)-(r+s3*r3)])
        return resid
    for s1 in (1,-1):
        for s2 in (1,-1):
            for s3 in (1,-1):
                f=mk(s1,s2,s3)
                for x0 in seeds:
                    x=x0.copy()
                    for it in range(400):
                        r=f(x)
                        if np.max(np.abs(r))<1e-12: break
                        eps=1e-7
                        J=np.zeros((3,3))
                        for j in range(3):
                            e=np.zeros(3);e[j]=eps
                            J[:,j]=(f(x+e)-r)/eps
                        try: step=np.linalg.solve(J,r)
                        except Exception: break
                        n=np.linalg.norm(step)
                        if n>1.0: step*=1.0/n
                        x=x-step
                    r=f(x)
                    if np.max(np.abs(r))>1e-8: continue
                    rr=abs(x[2])
                    if rr<1e-4 or rr>100: continue
                    if not any(np.linalg.norm(x[:2]-t[0])<1e-6 and abs(rr-t[1])<1e-6 and t[2]==(s1,s2,s3) for t in sols):
                        sols.append((x[:2].copy(),rr,(s1,s2,s3)))
    return sols

def main():
    rng=np.random.RandomState(37)
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<200:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        hh=hosts(p,*q)
        mA=mixt_at(q[0],q[1],q[2])
        mB=mixt_at(q[1],q[2],q[0])
        mC=mixt_at(q[2],q[0],q[1])
        if mA is None or mB is None or mC is None: continue
        worlds.append((q,p,hh,mA,mB,mC))
    print('worlds:',len(worlds),flush=True)
    q0,p0,h0,mA0,mB0,mC0=worlds[0]
    sols=apollonius_all(mA0[0],mA0[1],mB0[0],mB0[1],mC0[0],mC0[1])
    print('solutions world0:',len(sols),flush=True)
    hits=[]
    for si,(cc,rr,sgn) in enumerate(sols):
        for cn in ('I','O','H','N','K','G','Fe','Fa'):
            if cn not in p0: continue
            if abs(np.linalg.norm(p0[cn]-cc)-rr)/max(rr,1e-9)<1e-7:
                ok=True
                for q,p,hh,mA,mB,mC in worlds[1:]:
                    sw=apollonius_all(mA[0],mA[1],mB[0],mB[1],mC[0],mC[1])
                    match=[t for t in sw if t[2]==sgn]
                    if cn not in p or not any(abs(np.linalg.norm(p[cn]-t[0])-t[1])/max(t[1],1e-9)<1e-5 for t in match):
                        ok=False;break
                if ok:
                    hits.append((sgn,cn))
                    print('THROUGH signs',sgn,'passes through',cn,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
