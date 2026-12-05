# pure-config scan fp64: harmonic quads, 14 natural objects, collinear triples + concyc quadruples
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
        th=0;pts=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]));th+=arc
        quads.append(np.array(pts))
    return quads
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-12: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
def coldev(A,B,C):
    v=B-A
    n=np.linalg.norm(v)
    if n<1e-9: return 0.0
    return abs(np.cross(v,C-A))/n
def angat(U,V,W):
    d1=U-V;d2=W-V
    return np.arccos(np.clip(np.dot(d1,d2)/(np.linalg.norm(d1)*np.linalg.norm(d2)),-1,1))
def ccdev(W1,W2,W3,W4):
    try:
        a1=angat(W1,W2,W3);a2=angat(W1,W4,W3)
    except Exception: return 9
    return min(abs(a1-a2),abs(a1+a2-np.pi))
t0=time.time()
quads=gen_harm(40,100)
objs=[]
for P in quads:
    A,B,C,D=P
    O=np.zeros(2)
    E=lineX(A,C,B,D)
    Tac=np.linalg.solve(np.array([A,C]),np.ones(2)) if abs(np.linalg.det(np.array([A,C])))>1e-9 else None
    Tbd=np.linalg.solve(np.array([B,D]),np.ones(2)) if abs(np.linalg.det(np.array([B,D])))>1e-9 else None
    if Tac is None or Tbd is None or np.linalg.norm(Tac)>50 or np.linalg.norm(Tbd)>50:
        objs.append(None);continue
    objs.append({'A':A,'B':B,'C':C,'D':D,'O':O,'E':E,'Tac':Tac,'Tbd':Tbd,
        'mAB':(A+B)/2,'mBC':(B+C)/2,'mCD':(C+D)/2,'mDA':(D+A)/2,'mAC':(A+C)/2,'mBD':(B+D)/2})
objs=[o for o in objs if o]
print('instances',len(objs),flush=True)
keys=list(objs[0].keys())
trihits=[];quadhits=[]
for t in itertools.combinations(keys,3):
    s=set(t)
    if s<={'A','C','E'} or s<={'B','D','E'}: continue
    if s=={'B','D','Tac'} or s=={'A','C','Tbd'}: continue  # classical known
    devs=[coldev(o[t[0]],o[t[1]],o[t[2]]) for o in objs]
    if max(devs)<1e-9:
        trihits.append(t);print('TRIPLE',t,'maxdev %.1e'%max(devs),flush=True)
for q in itertools.combinations(keys,4):
    if set(q)<={'A','B','C','D'}: continue
    devs=[]
    ok=True
    for o in objs:
        dv=ccdev(o[q[0]],o[q[1]],o[q[2]],o[q[3]])
        devs.append(dv)
    if max(devs)<1e-9:
        quadhits.append(q);print('CONCYC',q,'maxdev %.1e'%max(devs),flush=True)
print('time',time.time()-t0,'triples',len(trihits),'quads',len(quadhits),flush=True)
pickle.dump((trihits,quadhits),open('config_fp64_hits.pkl','wb'))
