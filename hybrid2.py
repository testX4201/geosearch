# hybrid2: same X-constraint grammar, but conclusions: lines A1B1,C1D1,A1C1.. pass through
# notable seeds (E, Tac, Tbd, O) or concur. Real G5 conclusion shape.
exec(open('hybrid_scan.py').read().split('random.seed(7)')[0])
import numpy as np, random, time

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
    return {'E':E,'O':np.zeros(2),'Tac':Tac,'Tbd':Tbd}

random.seed(19)
hq=gen(5,5,True);gq=gen(5,77,False)
print('instances ok',flush=True)
f=open('hybrid2_hits.log','a')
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
        tr = b==c2a or b==d or a==c2a or a==d
        if len(used)==4 and not tr: break
    def evalfam(qs):
        out=[]
        for pts in qs:
            X=solve(pts,sys)
            if X is None: return None
            A1=[secX(X,pts[v]) for v in range(4)]
            if any(a is None for a in A1): return None
            nt_=build_notable(pts)
            if nt_ is None or nt_['E'] is None: return None
            # min over line-pairs and notable points of collinearity
            best=(9,None)
            for i,j in [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]:
                for nm,p in nt_.items():
                    d=coldev(A1[i],A1[j],p)
                    if d<best[0]: best=(d,(i,j,nm))
            out.append(best)
        return out
    dh=evalfam(hq);dg=evalfam(gq)
    if dh is None or dg is None: continue
    # consistent structure AND machine floor in harm, failing in generic
    keyh=set(b[1] for b in dh);keyg=set(b[1] for b in dg)
    if len(keyh)==1:
        mh=max(b[0] for b in dh)
        mg=max(b[0] for b in dg if b[1]==list(keyh)[0]) if all(b[1]==list(keyh)[0] for b in dg) else 1.0
        if mh<1e-8 and mg>1e-3:
            nh+=1
            f.write(f'passthru {sys} {list(keyh)[0]}\n');f.flush()
            print('HIT',sys,list(keyh)[0],'%.2e'%mh,'%.2e'%mg,flush=True)
    if nt%1000==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
