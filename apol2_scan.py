"""Wedge Apollonius: circles tangent to the 3 vertex-mixtilinear incircles; test through-centers."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from mixt import solve_mixt, pick_mixtincircle

def wedge3(A,B,C):
    out={}
    for nm,(V,U,W) in {'mxA':(A,B,C),'mxB':(B,C,A),'mxC':(C,A,B)}.items():
        sols=solve_mixt(V,U,W)
        best=pick_mixtincircle(sols,V,U,W)
        if best is not None: out[nm]=(best[:2],best[2])
    return out

def apollonius(c1,r1,c2,r2,c3,r3):
    """all circles tangent to three given circles, sign combos s1,s2,s3 in {+1,-1} (external/internal)"""
    sols=[]
    def mk(s1,s2,s3):
        def resid(x):
            c=x[:2];r=abs(x[2])
            return np.array([np.linalg.norm(c-c1)-(r+s1*r1),
                             np.linalg.norm(c-c2)-(r+s2*r2),
                             np.linalg.norm(c-c3)-(r+s3*r3)])
        return resid
    seeds=[]
    ctr=(c1+c2+c3)/3
    for scale in (0.3,1.0,3.0,10.0):
        seeds.append(np.array([ctr[0],ctr[1],scale*(r1+r2+r3)/3]))
    seeds.append(np.array([0.,0.,1.0]))
    for s1 in (1,-1):
        for s2 in (1,-1):
            for s3 in (1,-1):
                f=mk(s1,s2,s3)
                for x0 in seeds:
                    x=x0.copy()
                    for it in range(300):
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
                    else: continue
                    r=f(x)
                    if np.max(np.abs(r))>1e-8: continue
                    rr=abs(x[2])
                    if rr<1e-4 or rr>50: continue
                    if not any(np.linalg.norm(x[:2]-t[0])<1e-6 and abs(rr-t[1])<1e-6 for t in sols):
                        sols.append((x[:2].copy(),rr,(s1,s2,s3)))
    return sols

def main():
    rng=np.random.RandomState(3)
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<150:
        tries+=1
        q=norm_tri(rng)
        A,B,C=q
        w3=wedge3(A,B,C)
        if len(w3)<3: continue
        p=build_feur_pool(A,B,C)
        if p is None or len(p)<20: continue
        worlds.append((q,w3,p))
    print('worlds:',len(worlds),flush=True)
    if len(worlds)<3: return
    q0,w30,p0=worlds[0]
    c1,r1=w30['mxA'];c2,r2=w30['mxB'];c3,r3=w30['mxC']
    sols=apollonius(c1,r1,c2,r2,c3,r3)
    print('apollonius solutions world0:',len(sols),flush=True)
    centers=['I','O','H','G','N','K']
    hits=[]
    for si,(cc,rr,sgn) in enumerate(sols):
        for cn in centers:
            if cn not in p0: continue
            if abs(np.linalg.norm(p0[cn]-cc)-rr)<1e-7:
                # confirm across worlds: rebuild per world, track matching solution by sign combo
                ok=True
                for q,w3,p in worlds[1:]:
                    c1w,r1w=w3['mxA'];c2w,r2w=w3['mxB'];c3w,r3w=w3['mxC']
                    sw=apollonius(c1w,r1w,c2w,r2w,c3w,r3w)
                    match=[t for t in sw if t[2]==sgn]
                    if not match: ok=False;break
                    found=False
                    for ccw,rrw,_ in match:
                        if cn in p and abs(np.linalg.norm(p[cn]-ccw)-rrw)<1e-6: found=True;break
                    if not found: ok=False;break
                if ok:
                    hits.append((sgn,cn))
                    print('APOL-THROUGH signs',sgn,'passes through',cn,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
