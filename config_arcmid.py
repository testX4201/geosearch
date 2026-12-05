# arc-midpoint config scan fp64: cyclic HARMONIC quads; objects incl midpoints of arcs AB,BC,CD,DA
# (arc midpoints = where angle bisectors meet circumcircle — classical olympiad fodder)
import numpy as np, itertools, warnings, pickle, time
warnings.filterwarnings('ignore')
def gen_harm(n,seed):
    r=np.random.RandomState(seed);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        for it in range(60):
            dd=2*np.pi-a-b-cc
            f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
            df=np.sin(a/2)*0.5*np.cos(cc/2)+np.sin(b/2)*0.5*np.cos(dd/2)
            if abs(df)<1e-9: break
            cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4: continue
        th=0;pts=[];mids=[];angs=[]
        aa=[a,b,cc,dd]
        for arc in aa:
            angs.append(th)
            pts.append(np.array([np.cos(th),np.sin(th)]))
            mids.append(np.array([np.cos(th+arc/2),np.sin(th+arc/2)]))
            th+=arc
        quads.append((np.array(pts),mids))
    return quads
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-12: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
def coldev(A,B,C):
    v=B-A
    n=np.linalg.norm(v)
    if n<1e-9: return 9
    return abs(np.cross(v,C-A))/n
def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-12: return 0
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def ccdev(W1,W2,W3,W4):
    a1=angat(W1,W2,W3);a2=angat(W1,W4,W3)
    return min(abs(a1-a2),abs(a1+a2-np.pi))
t0=time.time()
objs=[]
for P,mids in gen_harm(40,100):
    A,B,C,D=P
    Mab,Mbc,Mcd,Mda=mids
    O=np.zeros(2)
    E=lineX(A,C,B,D)
    if E is None: continue
    det=np.linalg.det(np.array([A,C]))
    if abs(det)<1e-9: continue
    Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
    Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    if np.linalg.norm(Tac)>50 or np.linalg.norm(Tbd)>50: continue
    objs.append({'A':A,'B':B,'C':C,'D':D,'O':O,'E':E,'Tac':Tac,'Tbd':Tbd,
        'Mab':Mab,'Mbc':Mbc,'Mcd':Mcd,'Mda':Mda})
print('instances',len(objs),flush=True)
keys=list(objs[0].keys())
trihits=[];quadhits=[]
for t in itertools.combinations(keys,3):
    s=set(t)
    if s<={'A','C','E'} or s<={'B','D','E'}: continue
    if s=={'B','D','Tac'} or s=={'A','C','Tbd'}: continue
    devs=[coldev(o[t[0]],o[t[1]],o[t[2]]) for o in objs]
    if max(devs)<1e-9:
        trihits.append(t);print('TRIPLE',t,'%.1e'%max(devs),flush=True)
for q in itertools.combinations(keys,4):
    if set(q)<={'A','B','C','D'}: continue
    devs=[ccdev(o[q[0]],o[q[1]],o[q[2]],o[q[3]]) for o in objs]
    if max(devs)<1e-9:
        quadhits.append(q);print('CONCYC',q,'%.1e'%max(devs),flush=True)
print('time',time.time()-t0,'triples',len(trihits),'quads',len(quadhits),flush=True)
pickle.dump((trihits,quadhits),open('arcmid_hits.pkl','wb'))
