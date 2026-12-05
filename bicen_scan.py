# bicentric hybrid scan: X-constraint + re-intersection grammar in bicentric quads (fp64 CPU).
# DA-1 gate: unique interior solution. conclusions: passthrough of A1-pair lines through
# notable points incl. incircle center I and touchpoints. ccyc among A1..D1.
exec(open('hybrid_scan.py').read().split('random.seed(7)')[0])
import numpy as np, random, time

def gen_bicentric(n,seed):
    rng=np.random.RandomState(seed);qs=[]
    tries=0
    while len(qs)<n and tries<3000:
        tries+=1
        al=rng.rand()*0.9+0.44;be=rng.rand()*0.9+0.44
        S=2*np.pi-al-be
        tgt=np.sin(be/2)-np.sin(al/2)
        lo,hi=0.05,S-0.10
        if hi<=lo: continue
        for _ in range(80):
            mid=(lo+hi)/2
            val=np.sin(mid/2)-np.sin((S-mid)/2)
            if val<tgt: lo=mid
            else: hi=mid
        ga=(lo+hi)/2;de=S-ga
        if min(ga,de)<0.3: continue
        th=0;pts=[]
        for arc in [al,be,ga,de]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            th+=arc
        # verify AB+CD=BC+DA chord condition
        def chord(p,q): return np.linalg.norm(p-q)
        A,B,C,D=pts
        if abs(chord(A,B)+chord(C,D)-chord(B,C)-chord(D,A))<1e-9:
            qs.append(pts)
    return qs

def incircle(pts):
    # incircle center of tangential polygon: intersection of angle bisectors; use weighted incenter
    A,B,C,D=pts
    def bisect(P,Q,R):
        d1=(P-Q)/np.linalg.norm(P-Q);d2=(R-Q)/np.linalg.norm(R-Q)
        return d1+d2
    bB=bisect(A,B,C);bD=bisect(C,D,A)
    # line from B along bB, from D along bD
    def lineX(P1,P2,P3,P4):
        x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
        den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
        if abs(den)<1e-11: return None
        return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
    return lineX(B,B+bB,D,D+bD)

def inside(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        c=np.cross(b-a,X-a)
        if abs(c)<1e-9: return False
        s+=1 if c>0 else -1
    return abs(s)==4

def solve_all(pts,sys,nstarts=20,seed=0):
    rng=np.random.RandomState(seed)
    xs=[];M=np.mean(np.array(pts),0)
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
    I=incircle(pts)
    try:
        Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
        Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    except: return None
    if E is None or I is None: return None
    return {'E':E,'O':np.zeros(2),'Tac':Tac,'Tbd':Tbd,'I':I}

random.seed(31)
bq=gen_bicentric(6,5)
gq=gen(6,77,False)
print('bicentric instances',len(bq),flush=True)
f=open('bicen_hits.log','a')
t0=time.time();nt=0;nh=0
while time.time()-t0<2100:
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
    for pts in bq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: ok=False;break
        sols.append(xi[0])
    if not ok: continue
    # bicentric test
    def evalq(pts,X):
        A1=[secX(X,pts[v]) for v in range(4)]
        if any(a is None for a in A1): return None
        nt_=build_notable(pts)
        if nt_ is None: return None
        best=(9,None)
        for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]:
            for nm,p in nt_.items():
                dd=coldev(A1[i],A1[j],p)
                if dd<best[0]: best=(dd,(i,j,nm))
        return (best,ccdev(*A1))
    H=[evalq(pts,X) for pts,X in zip(bq,sols)]
    if any(h is None for h in H): continue
    # generic-cyclic comparison (same grammar in generic quads, no gate requirement there)
    G=[]
    for pts in gq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: G.append(None);continue
        G.append(evalq(pts,xi[0]))
    keys=set(h[0][1] for h in H)
    if len(keys)==1:
        k=list(keys)[0]
        mh=max(h[0][0] for h in H)
        mgvals=[g[0][0] for g in G if g is not None and g[0][1]==k]
        mg=max(mgvals) if mgvals else 1.0
        if mh<1e-8 and mg>1e-3:
            nh+=1;f.write(f'BICEN {sys} {k}\n');f.flush()
            print('HIT',sys,k,flush=True)
    mhc=max(h[1] for h in H)
    mgc=max(g[1] for g in G if g is not None) if any(g is not None for g in G) else 9
    if mhc<1e-8 and mgc>1e-3:
        nh+=1;f.write(f'BICENccyc {sys}\n');f.flush()
        print('HITccyc',sys,flush=True)
    if nt%100==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
