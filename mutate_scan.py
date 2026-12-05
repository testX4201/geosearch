# mutation-neighborhood scan around ANTI-1: all systems within edit distance 1-2 of
# base system, filtered by DA-1 gate (unique interior solution in all instances),
# tested for diameter/notable-point passthrough conclusions machine-floor harm, failing generic.
exec(open('hybrid_scan.py').read().split('random.seed(7)')[0])
import numpy as np, itertools, time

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
    try:
        Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
        Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    except: return None
    if E is None: return None
    return {'E':E,'O':np.zeros(2),'Tac':Tac,'Tbd':Tbd}

hq=gen(6,5,True);gq=gen(6,77,False)
BASE=[((1,3),(2,0)),((3,0),(2,3))]
# mutation space: each constraint is pair of ordered pairs; mutate each vertex entry over 0-3 keeping pair distinct
def variants(pair):
    out=set()
    for pos in range(2):
        for nv in range(4):
            l=list(pair)
            l[pos]=nv
            if l[0]!=l[1]: out.add(tuple(l))
    return sorted(out)
def sysvariants(sys):
    out=set()
    for ci in range(2):
        for si in range(2):
            for vp in variants(sys[ci][si]):
                news=[list(sys[0]),list(sys[1])]
                news[ci][si]=vp
                key=(tuple(news[0]),tuple(news[1]))
                out.add(key)
    return sorted(out)

sv=sysvariants(BASE)
print('mutation systems:',len(sv),flush=True)
f=open('mutate_hits.log','a')
t0=time.time();nh=0
for si,sys in enumerate(sv):
    sys=[tuple(map(tuple,c)) for c in sys]
    # gate: unique interior in all harmonic instances
    sols=[];ok=True
    for pts in hq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: ok=False;break
        sols.append(xi[0])
    if not ok: continue
    # test all passthroughs + ccyc
    def evalq(pts,X):
        A1=[secX(X,pts[v]) for v in range(4)]
        if any(a is None for a in A1): return None
        nt_=build_notable(pts)
        if nt_ is None: return None
        res={}
        for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]:
            for nm,p in nt_.items():
                res[(i,j,nm)]=coldev(A1[i],A1[j],p)
        res['ccyc']=ccdev(*A1)
        return res
    H=[evalq(pts,X) for pts,X in zip(hq,sols)]
    if any(h is None for h in H): continue
    # generic comparison: need unique interior in generic too (else content meaningless)
    G=[]
    for pts in gq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: G.append(None);continue
        G.append(evalq(pts,xi[0]))
    for key in H[0]:
        if key=='ccyc':
            mh=max(h[key] for h in H)
            mgvals=[g[key] for g in G if g is not None]
            mg=max(mgvals) if mgvals else 9
        else:
            mh=max(h[key] for h in H)
            mg=max(g[key] for g in G if g is not None) if any(g is not None for g in G) else 9
        if mh<1e-8 and mg>1e-3:
            nh+=1
            f.write(f'MUT {sys} {key} h{mh:.1e} g{mg:.1e}\n');f.flush()
            print('HIT',sys,key,'%.1e'%mh,'%.1e'%mg,flush=True)
    if si%50==0: print('progress',si,'gate-pass-scanning',nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',len(sv),nh,flush=True)
