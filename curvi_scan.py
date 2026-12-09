"""Curvilinear incircles tangent to two sides + host circles (BIC),(BHC),w9; Apollonius chains."""
import numpy as np
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from apol2_scan import apollonius
from mixt import solve_mixt, pick_mixtincircle

def solve_curvi(V,U,W,hc,hr,internal=True,iters=200):
    """circle tangent to lines VU,VW and tangent (internally/externally) to host circle (hc,hr)."""
    def lnform(X,Y):
        v=Y-X
        a=-v[1];b=v[0]
        c=-(a*X[0]+b*X[1])
        n=np.hypot(a,b)
        return np.array([a/n,b/n,c/n])
    l1=lnform(V,U);l2=lnform(V,W)
    sgn=1.0 if internal else -1.0
    outs=[]
    mid=(U+W)/2
    starts=[]
    for t in (0.3,0.55,0.8):
        base=V*(1-t)+mid*t*0.6
        for r in (0.1,0.3,0.7):
            starts.append(np.array([base[0],base[1],r]))
    starts.append(np.array([hc[0],hc[1],hr*0.4]))
    for s1 in (1,-1):
        for s2 in (1,-1):
            def resid2(x,s1=s1,s2=s2):
                c=x[:2];r=x[2]
                return np.array([s1*(l1[0]*c[0]+l1[1]*c[1]+l1[2])-r,
                                 s2*(l2[0]*c[0]+l2[1]*c[1]+l2[2])-r,
                                 np.linalg.norm(c-hc)-(hr+sgn*r) if not internal else np.linalg.norm(c-hc)-(hr-r)])
            for x0 in starts:
                x=x0.copy()
                for it in range(iters):
                    r=resid2(x)
                    if np.max(np.abs(r))<1e-13: break
                    eps=1e-7
                    J=np.zeros((3,3))
                    for j in range(3):
                        e=np.zeros(3);e[j]=eps
                        J[:,j]=(resid2(x+e)-r)/eps
                    try: step=np.linalg.solve(J,r)
                    except Exception: break
                    if np.linalg.norm(step)>0.5: step*=0.5/np.linalg.norm(step)
                    x=x-step
                else: continue
                r=resid2(x)
                if np.max(np.abs(r))>1e-9: continue
                if x[2]<1e-5 or x[2]>30: continue
                if not any(np.linalg.norm(x[:2]-t[:2])<1e-7 and abs(x[2]-t[2])<1e-7 for t in outs):
                    outs.append(x)
    return outs

def hosts(p,A,B,C):
    h={}
    cBIC=circle3(B,p['I'],C)
    if cBIC[0] is not None: h['BIC']=cBIC
    cBHC=circle3(B,p['H'],C)
    if cBHC[0] is not None: h['BHC']=cBHC
    if 'Mb' in p and 'Mc' in p and 'Ha' in p:
        c9=circle3(p['Mb'],p['Mc'],p['Ha'])
        if c9[0] is not None: h['w9']=c9
    return h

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
    # curvilinear at vertex A tangent to two sides + each host; mirror at B,C
    # B-C symmetric predicate: the A-vertex curvilinear tangent-to-host circle passes through centers,
    # or its tangency point with host lies on lines, or mirror pairs (at B,C) interact
    for hn in ('BIC','BHC','w9'):
        hc,hr=h0[hn]
        solsA=solve_curvi(A,B,C,hc,hr)
        print(hn,'vertexA solutions:',len(solsA),flush=True)
        # check coincidences: any solution center on AI? passing through notable points?
        for si,x in enumerate(solsA):
            cx,radi=x[:2],x[2]
            for cn in ('I','O','H','N','K','G'):
                if cn in p0 and abs(np.linalg.norm(p0[cn]-cx)-radi)<1e-7:
                    print('CURVI-THROUGH',hn,'A-vertex sol%d passes through'%si,cn,flush=True)
                    hits.append((hn,si,cn))
    print('stage1 hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
