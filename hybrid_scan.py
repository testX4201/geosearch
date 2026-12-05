# HYBRID scan: X from 2-angle constraints in harmonic quads, re-intersections of
# X-cevians (lines XV) with circumcircle -> A1..D1, incidences among them.
# The re-intersection motif of real G5+ problems, untried until now. fp64 CPU.
# generic-cyclic comparison in-scan. transitive-isosceles systems excluded.
import numpy as np, random, time
import warnings; warnings.filterwarnings('ignore')

def gen(n,seed,harm):
    r=np.random.RandomState(seed);qs=[]
    while len(qs)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        if harm:
            for it in range(60):
                dd=2*np.pi-a-b-cc
                f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
                h=1e-9;dd2=2*np.pi-a-b-(cc+h)
                f2=np.sin(a/2)*np.sin((cc+h)/2)-np.sin(b/2)*np.sin(dd2/2)
                df=(f2-f)/h
                if abs(df)<1e-9: break
                cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4 or cc>5.5: continue
        th=0;pts=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            th+=arc
        qs.append(pts)
    return qs

def angV(pts,X,v,o):
    d1=X-pts[v];d2=pts[o]-pts[v]
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-12: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))

def resid(pts,X,sys):
    out=[]
    for c in sys:
        out.append(angV(pts,X,c[0][0],c[0][1])-angV(pts,X,c[1][0],c[1][1]))
    return np.array(out)

def solve(pts,sys):
    best=None;bestn=9
    for trial in range(12):
        X=np.array([np.cos(trial),np.sin(trial)])*0.3+np.mean(pts,0)*0.5
        for it in range(60):
            r=resid(pts,X,sys)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(pts,X+e,sys)-r)/h
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            X=X-step
        r=resid(pts,X,sys)
        nrm=max(abs(r))
        # inside test
        def inside(X,pts):
            s=0
            for i in range(4):
                a=pts[i];b=pts[(i+1)%4]
                c=np.cross(b-a,X-a)
                if abs(c)<1e-9: return False
                s+=1 if c>0 else -1
            return abs(s)==4
        if nrm<1e-9 and inside(X,pts) and nrm<bestn:
            bestn=nrm;best=X.copy()
    return best

def secX(X,V):
    u=V-X;uu=np.dot(u,u)
    if uu<1e-12: return None
    return X+(np.dot(X,X)-1)/uu*u

def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def ccdev(W1,W2,W3,W4):
    a1=angat(W1,W2,W3);a2=angat(W1,W4,W3)
    if a1>=9 or a2>=9: return 9
    return min(abs(a1-a2),abs(a1+a2-np.pi))
def coldev(A,B,C):
    v=B-A;n=np.linalg.norm(v)
    if n<1e-9: return 9
    return abs(np.cross(v,C-A))/n

random.seed(7)
hq=gen(10,5,True);gq=gen(10,77,False)
print('instances',len(hq),len(gq),flush=True)

def transitive(sys):
    # exclude systems where the two constraints force equality transitively (shared angle value structure)
    (a,b),(c,d)=sys[0],sys[1]
    # transitive if c1 rhs == c2 rhs or c1 shares a full angle pair with c2
    return b==c or b==d or a==c or a==d or b[::-1]==c or b[::-1]==d

t0=time.time();nt=0;nh=0
f=open('hybrid_hits.log','a')
while time.time()-t0<2400:
    nt+=1
    # random 2-constraint system, 4-vertex spanning
    vs=list(range(4))
    while True:
        c1=(tuple(random.sample(range(4),2)),tuple(random.sample(range(4),2)))
        c2=(tuple(random.sample(range(4),2)),tuple(random.sample(range(4),2)))
        sys=[c1,c2]
        used=set()
        for c in sys: 
            for pair in c: used.update(pair)
        if len(used)==4 and not transitive(sys): break
    def evalfam(qs):
        devs=[]
        for pts in qs:
            X=solve(pts,sys)
            if X is None: return None
            A1=[secX(X,pts[v]) for v in range(4)]
            if any(a is None for a in A1): return None
            # degeneracy: A1 distinct from each other and vertices
            ok=True
            for i in range(4):
                for j in range(i+1,4):
                    if np.linalg.norm(A1[i]-A1[j])<0.02: ok=False
            if not ok: return None
            cc=ccdev(*A1)
            cl=min(coldev(A1[i],A1[j],A1[k]) for i,j,k in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)])
            devs.append((cc,cl))
        return devs
    dh=evalfam(hq);dg=evalfam(gq)
    if dh is None or dg is None: continue
    for kind,i in (('ccyc',0),('coll',1)):
        mh=max(d[i] for d in dh);mg=max(d[i] for d in dg)
        if mh<1e-8 and mg>1e-3:
            nh+=1
            f.write(f'{kind} {sys}\n');f.flush()
            print('HIT',kind,sys,'h','%.2e'%mh,'g','%.2e'%mg,flush=True)
    if nt%300==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
