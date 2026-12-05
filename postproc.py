# postprocess mega hits: for each unique (tag,sys), test in generic cyclic quads fp64 — tag GENERIC (dead) or HARMONIC-SPECIFIC (survivor)
import numpy as np, warnings, ast, sys
warnings.filterwarnings('ignore')
def gen_cyc(n,seed,harmonic):
    r=np.random.RandomState(seed);quads=[]
    tries=0
    while len(quads)<n and tries<5000:
        tries+=1
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        if harmonic:
            for it in range(60):
                dd=2*np.pi-a-b-cc
                f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
                df=np.sin(a/2)*0.5*np.cos(cc/2)+np.sin(b/2)*0.5*np.cos(dd/2)
                if abs(df)<1e-9: break
                cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4 or dd>4.6 or cc>4.6: continue
        th=0;pts=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]));th+=arc
        quads.append(np.array(pts))
    return quads
def angat(U,V,W):
    d1=U-V;d2=W-V
    return np.arccos(np.clip(np.dot(d1,d2)/(np.linalg.norm(d1)*np.linalg.norm(d2)),-1,1))
def resid(P,X,sysq):
    return np.array([angat(X,P[v],P[o1])-angat(X,P[w],P[o2]) for (v,o1),(w,o2) in sysq])
def inside(P,X):
    s=[np.cross(P[(i+1)%4]-P[i],X-P[i]) for i in range(4)]
    return all(x>0 for x in s) or all(x<0 for x in s)
def solve(P,sysq):
    c0=P.mean(0)
    for trial in range(40):
        X=c0+(np.random.rand(2)-0.5)*1.6 if trial else c0.copy().astype(float)
        for it in range(250):
            r=resid(P,X,sysq)
            if np.max(np.abs(r))<1e-13: break
            J=np.zeros((2,2))
            for j,e in enumerate([np.array([1e-9,0.]),np.array([0.,1e-9])]):
                J[:,j]=(resid(P,X+e,sysq)-r)/1e-9
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            X=X-step
        if np.max(np.abs(resid(P,X,sysq)))<1e-11 and inside(P,X): return X
def secondX(X,V):
    u=V-X
    t2=(np.dot(X,X)-1)/np.dot(u,u)
    return X+t2*u
def foot(X,A,B):
    v=B-A
    return A+np.dot(X-A,v)/np.dot(v,v)*v
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-12: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
def coldev(A,B,C):
    v=B-A
    return abs(np.cross(v,C-A))/np.linalg.norm(v)
def ccdev(W1,W2,W3,W4):
    a1=angat(W1,W2,W3);a2=angat(W1,W4,W3)
    return min(abs(a1-a2),abs(a1+a2-np.pi))
def evalhit(P,X,tag):
    A,B,C,D=P
    E=lineX(A,C,B,D)
    F=[foot(X,P[k],P[(k+1)%4]) for k in range(4)]
    Q=[secondX(X,P[k]) for k in range(4)]
    import re
    m=re.match(r'Qcoll(\d)(\d)(\d)',tag)
    if m:
        i,j,k=map(int,m.groups())
        return coldev(Q[i],Q[j],Q[k])
    m=re.match(r'F(\d)Q(\d)E',tag)
    if m:
        i,j=map(int,m.groups())
        return coldev(F[i],Q[j],E)
    m=re.match(r'Q(\d)_v(\d)(\d)',tag)
    if m:
        i,a,b=map(int,m.groups())
        return coldev(Q[i],P[a],P[b])
    m=re.match(r'FQmix(\d)',tag)
    if m:
        qi=int(m.group(1))
        return ccdev(F[(qi+1)%4],F[(qi+2)%4],F[(qi+3)%4],Q[qi])
    return None
seen=set()
out=open('/tmp/mega_verified.log','a',buffering=1)
for line in open('/tmp/mega_hits.log'):
    try:
        parts=line.split()
        tag=parts[1]
        sysq=ast.literal_eval(' '.join(parts[3:-1]))
    except Exception: continue
    key=(tag,str(sysq))
    if key in seen: continue
    seen.add(key)
    res={}
    for label,harm in [('harm',True),('gen',False)]:
        devs=[]
        for P in gen_cyc(3,5,harm):
            X=solve(P,sysq)
            if X is None: continue
            d=evalhit(P,X,tag)
            if d is not None: devs.append(d)
        res[label]=devs
    hmax=max(res['harm']) if res['harm'] else 9
    gmax=max(res['gen']) if res['gen'] else 9
    verdict='HARMONIC-SPECIFIC' if (hmax<1e-8 and gmax>1e-2) else ('BOTH-EXACT(generic-trivial)' if gmax<1e-8 else 'INCONCLUSIVE')
    out.write('%s %s %s harmmax=%.2e genmax=%.2e\n'%(verdict,tag,sysq,hmax,gmax))
    print(verdict,tag,'%.1e/%.1e'%(hmax,gmax),flush=True)
