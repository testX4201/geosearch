# parallelism scan: X-constraint re-intersection grammar, conclusions A1A2-lines parallel to
# sides/diagonals/other re-intersection lines. DA-1 gate. harmonic family, generic comparison.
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

def pardev(P1,P2,Q1,Q2):
    d1=P2-P1;d2=Q2-Q1
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return abs(np.cross(d1,d2))/n

random.seed(37)
hq=gen(5,5,True);gq=gen(5,77,False)
print('ready',flush=True)
f=open('par_hits.log','a')
t0=time.time();nt=0;nh=0
while time.time()-t0<1500:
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
    for pts in hq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: ok=False;break
        sols.append(xi[0])
    if not ok: continue
    def evalq(pts,X):
        A1=[secX(X,pts[v]) for v in range(4)]
        if any(a is None for a in A1): return None
        pairs=[(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]
        ref=[]
        for i,j in pairs: ref.append(('s%d%d'%(i,j),pts[i],pts[j]))
        ref.append(('diagAC',pts[0],pts[2]));ref.append(('diagBD',pts[1],pts[3]))
        best=(9,None)
        for i,j in pairs:
            for nm,q1,q2 in ref:
                dd=pardev(A1[i],A1[j],q1,q2)
                if dd<best[0]: best=(dd,(i,j,nm))
        # also parallelism between pairs of re-intersection lines
        for (i,j),(k,l) in [((0,1),(2,3)),((0,2),(1,3)),((0,3),(1,2))]:
            dd=pardev(A1[i],A1[j],A1[k],A1[l])
            if dd<best[0]: best=(dd,(i,j,'rr%d%d'%(k,l)))
        return best
    H=[evalq(pts,X) for pts,X in zip(hq,sols)]
    if any(h is None for h in H): continue
    keys=set(h[1] for h in H)
    if len(keys)!=1: continue
    k=list(keys)[0]
    mh=max(h[0] for h in H)
    if mh>1e-8: continue
    # generic comparison
    mg=9
    gv=[]
    for pts in gq:
        xi=[x for x in solve_all(pts,sys) if inside(x,pts)]
        if len(xi)!=1: continue
        e=evalq(pts,xi[0])
        if e and e[1]==k: gv.append(e[0])
    if len(gv)>=2: mg=max(gv)
    else: continue
    if mg>1e-3:
        nh+=1
        f.write(f'PAR {sys} {k}\n');f.flush()
        print('HIT',sys,k,'%.1e'%mh,'%.1e'%mg,flush=True)
    if nt%100==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
