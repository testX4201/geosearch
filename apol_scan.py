"""Apollonius coupled-circle scan (supervisor lane 2): cyclic quads + circles tangent to
Omega, (PAB), (PCD). Solve numerically per quad via Newton; scan tangency points/centers
for exact incidences across quads. Bicentric and cyclic-only families both scanned —
hits must be compared across families (supervisor control)."""
import numpy as np, time, sys
from itertools import combinations
from bicen_mega import build_bicen, build_world, lineX, circle3, coll3, concyc4

def solve_tangent_circle(C1,r1,C2,r2,C3,r3,signs,x0=None,iters=200):
    """circle (x,r) tangent to circle i with sign s_i: dist(x,Ci) = r + s_i*r_i if s_i=+1 (external), or |r - r_i| internal variants simplified:
    use signed formulation: d_i = r - s_i*r_i won't capture all; instead use standard: for each circle, tangency means dist = r + r_i (external) or dist = |r - r_i| (internal).
    simplified convention here: signs[i]=+1 -> external tangency dist=r+ri; signs[i]=-1 -> circle i inside ours or we inside: use dist = r - ri with r>ri (they're inside ours) OR dist = ri - r (we inside). We encode: s=+1 ext, s=-1 ours contains i (dist = r - ri), s=+2 we inside i (dist = ri - r)."""
    x=x0.copy() if x0 is not None else np.array([0.3,0.3,0.3])
    def resid(x):
        out=[]
        for (C,ri),s in zip([(C1,r1),(C2,r2),(C3,r3)],signs):
            d=np.linalg.norm(x[:2]-C)
            if s==1: out.append(d-(x[2]+ri))
            elif s==-1: out.append(d-(x[2]-ri))
            else: out.append(d-(ri-x[2]))
        return np.array(out)
    for it in range(iters):
        r=resid(x)
        if np.max(np.abs(r))<1e-13: break
        eps=1e-7
        J=np.zeros((3,3))
        for j in range(3):
            e=np.zeros(3);e[j]=eps
            J[:,j]=(resid(x+e)-r)/eps
        try: step=np.linalg.solve(J,r)
        except Exception: return None
        nrm=np.linalg.norm(step)
        if nrm>0.5: step=step*0.5/nrm
        x=x-step
    if np.max(np.abs(resid(x)))>1e-9: return None
    if x[2]<1e-6 or x[2]>50: return None
    return x

def randcyc(rng):
    while True:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.35 or max(gaps)>3.5: continue
        def pt(x): return np.array([np.cos(x),np.sin(x)])
        A,B,C,D=[pt(a) for a in angs]
        V=build_world(A,B,C,D) if False else None
        return A,B,C,D

def main_probe():
    rng=np.random.RandomState(21)
    # quick probe: cyclic quads — does a circle tangent to OMG,(PAB),(PCD) exist robustly? scan its center/touchpoint incidences
    n=0
    data=[]
    while len(data)<10:
        A,B,C,D=randcyc(rng)
        P=lineX(A,C,B,D)
        if P is None: continue
        cPAB,rPAB=circle3(P,A,B)
        cPCD,rPCD=circle3(P,C,D)
        if cPAB is None or cPCD is None: continue
        O=np.array([0.0,0.0])
        sols=[]
        # internal-in-Omega tangency: s_OMG = +2 (we inside Omega, dist = 1 - r). vertex circles: try external (+1) and contained variants
        for sg in [(2,1,1),(2,-1,-1),(2,1,-1),(2,-1,1)]:
            for x0 in [np.array([0.2,0.2,0.2]),np.array([-0.3,0.1,0.15]),np.array([0.0,-0.4,0.3]),np.array([0.5,-0.2,0.2])]:
                sol=solve_tangent_circle(O,1.0,cPAB,rPAB,cPCD,rPCD,sg,x0=x0)
                if sol is not None:
                    # dedupe
                    if not any(np.linalg.norm(sol[:2]-s[:2])<1e-6 and abs(sol[2]-s[2])<1e-6 for s in sols):
                        sols.append(sol)
        data.append({'quad':(A,B,C,D),'P':P,'sols':sols,'cPAB':(cPAB,rPAB),'cPCD':(cPCD,rPCD)})
    print('quads with solutions:',sum(1 for d in data if d['sols']),'of',len(data))
    for d in data[:4]:
        print(' nsols:',len(d['sols']),[np.round(s,3) for s in d['sols']])

if __name__=='__main__':
    main_probe()
