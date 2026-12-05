# hybrid3: branch-aware re-intersection scan. The DA-1 gate as scan filter:
# require EXACTLY ONE interior solution per quad in ALL instances, then test conclusions on it.
# conclusions: A1C1/A1B1/.. through O/E/Tac/Tbd; ccyc/coll among A1..D1.
exec(open('hybrid_scan.py').read().split('random.seed(7)')[0])
import numpy as np, random, time

def inside(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        c=np.cross(b-a,X-a)
        if abs(c)<1e-9: return False
        s+=1 if c>0 else -1
    return abs(s)==4

def solve_all(pts,sys,nstarts=24,seed=0):
    rng=np.random.RandomState(seed)
    xs=[]
    M=np.mean(np.array(pts),0)
    for t in range(nstarts):
        Xx=M+rng.rand(2)*1.0-0.5
        for it in range(50):
            r=resid(pts,Xx,sys)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(pts,Xx+e,sys)-r)/h
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            Xx=Xx-step
        if max(abs(resid(pts,Xx,sys)))<1e-9:
            if not any(np.linalg.norm(Xx-u)<1e-6 for u in xs): xs.append(Xx)
    return xs

def build_notable(pts):
    A,B,C,D=pts
    def lineX(P1,P2,P3,P4):
        x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
        den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
        if abs(den)<1e-11: return None
        return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
    E=lineX(A,C,B,D)
    try:
        Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
        Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    except: return None
    if E is None: return None
    return {'E':E,'O':np.zeros(2),'Tac':Tac,'Tbd':Tbd}

random.seed(29)
hq=gen(5,5,True);gq=gen(5,77,False)
print('ready',flush=True)
f=open('hybrid3_hits.log','a')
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
        tr = b==c2a or b==d or a==c2a or a==d
        if len(used)==4 and not tr: break
    # interior uniqueness in ALL harmonic instances
    sols=[]
    ok=True
    for pts in hq:
        xs=solve_all(pts,sys,nstarts=20)
        xi=[x for x in xs if inside(x,pts)]
        if len(xi)!=1: ok=False;break
        sols.append(xi[0])
    if not ok: continue
    # conclusions on the unique interior solution
    def devs_for(qs,sols_h=None):
        out=[]
        for qi,pts in enumerate(qs):
            if sols_h is not None and qs is hq:
                X=sols[qi]
            else:
                xs=solve_all(pts,sys,nstarts=20)
                xi=[x for x in xs if inside(x,pts)]
                if len(xi)!=1: return None
                X=xi[0]
            A1=[secX(X,pts[v]) for v in range(4)]
            if any(a is None for a in A1): return None
            nt_=build_notable(pts)
            if nt_ is None: return None
            best=(9,None)
            for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]:
                for nm,p in nt_.items():
                    dd=coldev(A1[i],A1[j],p)
                    if dd<best[0]: best=(dd,(i,j,nm))
            cc=ccdev(*A1)
            out.append((best,cc))
        return out
    dh=devs_for(hq,True)
    dg=devs_for(gq)
    if dh is None or dg is None: continue
    keys=set(b[0][1] for b in dh)
    if len(keys)==1:
        k=list(keys)[0]
        mh=max(b[0][0] for b in dh)
        mgvals=[b[0][0] for b in dg]
        mg=max(mgvals)
        if mh<1e-8 and mg>1e-3:
            nh+=1
            f.write(f'UNIQ passthru {sys} {k}\n');f.flush()
            print('HIT',sys,k,'%.2e'%mh,'%.2e'%mg,flush=True)
    # ccyc among re-intersections
    mhc=max(b[1] for b in dh);mgc=max(b[1] for b in dg)
    if mhc<1e-8 and mgc>1e-3:
        nh+=1
        f.write(f'UNIQ ccyc {sys}\n');f.flush()
        print('HITccyc',sys,flush=True)
    if nt%100==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
