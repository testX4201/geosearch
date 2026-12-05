# tangential-quad config scan fp64: incircle objects (incenter I, touchpoints T1..T4), vertices, E
import numpy as np, itertools, warnings, pickle, time
warnings.filterwarnings('ignore')
def gen_tang(n,seed):
    # tangential quad: tangent lengths e,f,g,h>0; vertices determined up to shape — parametrize by angles:
    # place incircle unit at origin, vertices = intersections of tangent lines at angles t1..t4
    r=np.random.RandomState(seed);quads=[]
    tries=0
    while len(quads)<n and tries<4000:
        tries+=1
        ts=np.sort(r.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([ts,[ts[0]+2*np.pi]]))
        if min(gaps)<0.35 or max(gaps)>np.pi*0.98: continue
        # tangent line at angle t: x cos t + y sin t = 1. vertex = intersection of consecutive tangents
        verts=[]
        ok=True
        for i in range(4):
            t1=ts[i];t2=ts[(i+1)%4]
            M=np.array([[np.cos(t1),np.sin(t1)],[np.cos(t2),np.sin(t2)]])
            if abs(np.linalg.det(M))<1e-9: ok=False;break
            verts.append(np.linalg.solve(M,np.ones(2)))
        if not ok: continue
        V=np.array(verts)
        # convexity/order check: vertices should be in convex position order — gaps sorted ensures roughly
        quads.append(V)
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
r=np.random.RandomState(7)
for V in gen_tang(60,7):
    # relabel so vertices in circular order — gen produces them in tangent order already
    A,B,C,D=V
    I=np.zeros(2)  # incenter at origin
    E=lineX(A,C,B,D)
    if E is None: continue
    # touchpoints: foot of perpendicular from I(=origin) to each side
    def foot0(P1,P2):
        v=P2-P1
        t=-np.dot(P1,v)/np.dot(v,v)
        return P1+t*v
    T1=foot0(A,B);T2=foot0(B,C);T3=foot0(C,D);T4=foot0(D,A)
    mAC=(A+C)/2;mBD=(B+D)/2
    objs.append({'A':A,'B':B,'C':C,'D':D,'I':I,'E':E,'T1':T1,'T2':T2,'T3':T3,'T4':T4,'mAC':mAC,'mBD':mBD})
print('instances',len(objs),flush=True)
keys=list(objs[0].keys())
trihits=[];quadhits=[]
for t in itertools.combinations(keys,3):
    s=set(t)
    if s<={'A','C','E'} or s<={'B','D','E'}: continue
    devs=[coldev(o[t[0]],o[t[1]],o[t[2]]) for o in objs]
    if max(devs)<1e-9:
        trihits.append(t);print('TRIPLE',t,'%.1e'%max(devs),flush=True)
for q in itertools.combinations(keys,4):
    devs=[ccdev(o[q[0]],o[q[1]],o[q[2]],o[q[3]]) for o in objs]
    if max(devs)<1e-9:
        quadhits.append(q);print('CONCYC',q,'%.1e'%max(devs),flush=True)
print('time',time.time()-t0,'triples',len(trihits),'quads',len(quadhits),flush=True)
pickle.dump((trihits,quadhits),open('tang_hits.pkl','wb'))
