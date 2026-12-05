# arcmid-concurrency scan in GENERIC cyclic quads — grammar shape of ISL 2023 G3.
# X from 2-angle constraints (DA-1 gate: unique interior), test X, arc-midpoint, side-intersection concurrent.
exec(open('inversion.py').read().split("if __name__")[0])
import numpy as np, random, time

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

def angV(pts,X,v,o):
    return angat(X,pts[v],pts[o])

def solve_sys(pts,sys,nstarts=20):
    def resid(X):
        return np.array([angV(pts,X,c[0][0],c[0][1])-angV(pts,X,c[1][0],c[1][1]) for c in sys])
    rng=np.random.RandomState(0)
    M=np.mean(np.array(pts),0)
    xs=[]
    for t in range(nstarts):
        X=M+rng.rand(2)*1.0-0.5
        for it in range(50):
            r=resid(X)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(X+e)-r)/h
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            X=X-step
        if max(abs(resid(X)))<1e-9:
            if not any(np.linalg.norm(X-u)<1e-6 for u in xs): xs.append(X)
    return xs

def arcmids(pts):
    # all four arc midpoints (of arcs AB,BC,CD,DA not containing other vertices — minor arcs)
    out={}
    for i,nm in enumerate(['AB','BC','CD','DA']):
        j=(i+1)%4
        t1=np.arctan2(pts[i][1],pts[i][0]);t2=np.arctan2(pts[j][1],pts[j][0])
        d=(t2-t1)%(2*np.pi)
        mid=t1+d/2
        out[nm]=np.array([np.cos(mid),np.sin(mid)])
    return out

random.seed(53)
gq=gen_cyc(5,5)
print('ready',flush=True)
f=open('arcmid_hits.log','a')
t0=time.time();nt=0;nh=0
while time.time()-t0<1900:
    nt+=1
    while True:
        c1=(tuple(random.sample(range(4),2)),tuple(random.sample(range(4),2)))
        c2=(tuple(random.sample(range(4),2)),tuple(random.sample(range(4),2)))
        sys=[c1,c2]
        used=set()
        for c in sys:
            for pair in c: used.update(pair)
        (a,b),(c2a,d)=sys[0],sys[1]
        tr=b==c2a or b==d or a==c2a or a==d
        if len(used)==4 and not tr: break
    sols=[];ok=True
    for pts in gq:
        xi=[x for x in solve_sys(pts,sys) if inside(x,pts)]
        if len(xi)!=1: ok=False;break
        sols.append(xi[0])
    if not ok: continue
    # test: X concurrent with arcmid and vertex-pair intersection
    best=(9,None)
    for pts,X in zip(gq,sols):
        am=arcmids(pts)
        qs={'ADBC':lineX(pts[0],pts[3],pts[1],pts[2]),'ABCD':lineX(pts[0],pts[1],pts[2],pts[3]),'diag':lineX(pts[0],pts[2],pts[1],pts[3])}
        for amn,amp in am.items():
            for qn,q in qs.items():
                if q is None: continue
                dd=coldev(X,amp,q)
                if dd<best[0]: best=(dd,(amn,qn))
    # need consistency: same key across instances — recompute per-key
    keys={}
    for pts,X in zip(gq,sols):
        am=arcmids(pts)
        qs={'ADBC':lineX(pts[0],pts[3],pts[1],pts[2]),'ABCD':lineX(pts[0],pts[1],pts[2],pts[3]),'diag':lineX(pts[0],pts[2],pts[1],pts[3])}
        for amn,amp in am.items():
            for qn,q in qs.items():
                if q is None: continue
                keys.setdefault((amn,qn),[]).append(coldev(X,amp,q))
    for k,v in keys.items():
        if len(v)==len(gq) and max(v)<1e-9:
            nh+=1
            f.write(f'ARCMID {sys} {k}\n');f.flush()
            print('HIT',sys,k,flush=True)
    if nt%200==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
