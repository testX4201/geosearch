# metric-mixed constraint scan: one angle constraint (conditional-existence shape) + one metric ratio constraint
import numpy as np, random, time
exec(open('inversion.py').read().split("if __name__")[0])
def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def inside(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        c=np.cross(b-a,X-a)
        if abs(c)<1e-9: return False
        s+=1 if c>0 else -1
    return abs(s)==4
def solve_sys(pts,resid,nstarts=14):
    rng=np.random.RandomState(0)
    M=np.mean(np.array(pts),0)
    xs=[]
    for t in range(nstarts):
        X=M+rng.rand(2)*1.2-0.6
        for it in range(60):
            r=resid(X)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(X+e)-r)/h
            try: step=np.linalg.solve(J,r)
            except Exception: break
            nn=np.linalg.norm(step)
            if nn>0.1: step*=0.1/nn
            X=X-step
        try:
            if max(abs(resid(X)))<1e-9:
                if not any(np.linalg.norm(X-u)<1e-6 for u in xs): xs.append(X)
        except Exception: pass
    return xs
def arcmid2(pts,i,j):
    t1=np.arctan2(pts[i][1],pts[i][0]);t2=np.arctan2(pts[j][1],pts[j][0])
    d=(t2-t1)%(2*np.pi)
    mid=t1+d/2
    return np.array([np.cos(mid),np.sin(mid)])
def arcmids(pts):
    return {'AB':arcmid2(pts,0,1),'BC':arcmid2(pts,1,2),'CD':arcmid2(pts,2,3),'DA':arcmid2(pts,3,0)}

def make_resid_mm(pts,cfix,cmet):
    # cfix: ('atX',v1,v2,(fv,fo1,fo2)) angle v1-X-v2 equals fixed angle (conditional-existence shape)
    # cmet: ('ratio',u1,u2,w1,w2) XA_u1/XA_u2 = side_w1/side_w2 style OR ('prod',u1,u2,w1,w2) XAu1*XAw1=XAu2*XAw2
    fv,fo1,fo2=cfix[3]
    fixed=angat(pts[fo1],pts[fv],pts[fo2])
    if cmet[0]=='ratio':
        u1,u2,e1,e2=cmet[1:]
        sw=np.linalg.norm(pts[e2]-pts[e1])
        def resid(X):
            a1=angat(pts[cfix[1]],X,pts[cfix[2]])-fixed
            d1=np.linalg.norm(X-pts[u1]);d2=np.linalg.norm(X-pts[u2])
            a2=d1/d2 - sw  # ratio equals a LENGTH — dimensionally arbitrary; better: ratio of distances equals ratio of sides
            return np.array([a1,a2])
        return resid
    if cmet[0]=='rr':
        # XAu1/XAu2 = |e1e3|/|e2e4| ratio-of-ratios — dimensionless
        u1,u2,e1,e2,f1,f2=cmet[1:]
        num=np.linalg.norm(pts[f1]-pts[e1]);den=np.linalg.norm(pts[f2]-pts[e2])
        if den<1e-9: den=1e-9
        rr=num/den
        def resid(X):
            a1=angat(pts[cfix[1]],X,pts[cfix[2]])-fixed
            d1=np.linalg.norm(X-pts[u1]);d2=np.linalg.norm(X-pts[u2])
            return np.array([a1, d1/max(d2,1e-9)-rr])
        return resid
    if cmet[0]=='prod':
        u1,u2,w1,w2=cmet[1:]
        def resid(X):
            a1=angat(pts[cfix[1]],X,pts[cfix[2]])-fixed
            return np.array([a1, np.linalg.norm(X-pts[u1])*np.linalg.norm(X-pts[w1])-np.linalg.norm(X-pts[u2])*np.linalg.norm(X-pts[w2])])
        return resid

random.seed(int(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 61)

def gen_harmonic(seed,n=6):
    rng=np.random.RandomState(seed)
    out=[]
    tries=0
    while len(out)<n and tries<n*80:
        tries+=1
        arcs=np.sort(rng.rand(3)*4.2+0.6)
        tB=arcs[0]
        tC=arcs[0]+arcs[1]
        if tC>5.8: continue
        A=np.array([1.0,0.0]);B=np.array([np.cos(tB),np.sin(tB)]);C=np.array([np.cos(tC),np.sin(tC)])
        AB=np.linalg.norm(B-A);BC=np.linalg.norm(C-B)
        def f(t):
            D=np.array([np.cos(t),np.sin(t)])
            return AB*np.linalg.norm(D-C)-BC*np.linalg.norm(D-A)
        ts=np.linspace(tC+0.3,2*np.pi-0.3,200)
        vals=[f(t) for t in ts]
        sol=None
        for i in range(len(ts)-1):
            if vals[i]==0 or vals[i]*vals[i+1]<0:
                lo,hi=ts[i],ts[i+1]
                for _ in range(60):
                    mid=(lo+hi)/2
                    if f(lo)*f(mid)<=0: hi=mid
                    else: lo=mid
                sol=(lo+hi)/2
                break
        if sol is None: continue
        D=np.array([np.cos(sol),np.sin(sol)])
        out.append([A,B,C,D])
    return out

gq=gen_harmonic(int(__import__('sys').argv[1]) if len(__import__('sys').argv)>1 else 61,6)
print('mm ready',flush=True)
f=open('mmh_hits.log','a')
t0=time.time();nt=0;nh=0
while time.time()-t0<1700:
    nt+=1
    v1,v2=random.sample(range(4),2)
    fv,fo1,fo2=random.sample(range(4),3)
    cfix=('atX',v1,v2,(fv,fo1,fo2))
    kind=random.choice(['rr','prod'])
    if kind=='rr':
        u1,u2=random.sample(range(4),2)
        e1,e2=random.sample(range(4),2)
        f1,f2=random.sample(range(4),2)
        cmet=('rr',u1,u2,e1,e2,f1,f2)
    else:
        u1,u2,w1,w2=random.sample(range(4),4)
        cmet=('prod',u1,u2,w1,w2)
    sols=[];ngood=0
    for pts in gq:
        resid=make_resid_mm(pts,cfix,cmet)
        xi=[x for x in solve_sys(pts,resid) if inside(x,pts)]
        if len(xi)==1: ngood+=1;sols.append(xi[0])
        else: sols.append(None)
    if ngood<2: continue
    pairs=[(p,x) for p,x in zip(gq,sols) if x is not None]
    keys={}
    for pts,X in pairs:
        am=arcmids(pts)
        qs={'ADBC':lineX(pts[0],pts[3],pts[1],pts[2]),'ABCD':lineX(pts[0],pts[1],pts[2],pts[3]),'diag':lineX(pts[0],pts[2],pts[1],pts[3])}
        for amn,amp in am.items():
            for qn,q in qs.items():
                if q is None: continue
                keys.setdefault((amn,qn),[]).append(coldev(X,amp,q))
    for k,v in keys.items():
        if len(v)==len(pairs) and max(v)<1e-9:
            ond=[]
            for pts,X in pairs:
                ond.append(min(coldev(pts[0],pts[2],X),coldev(pts[1],pts[3],X)))
            if max(ond)<1e-9: break
            nh+=1
            f.write(f'MMHIT {cfix} {cmet} {k}\n');f.flush()
            print('MMHIT',cfix,cmet,k,flush=True)
    if nt%50==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
