import sys; sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import mpmath as mp
mp.mp.dps=60
exec(open('verify50.py').read().split('rng=np.random.RandomState(7)')[0].split('worst=mp.mpf')[0])
rng=np.random.RandomState(7)
nq=3
angslist=[]
while len(angslist)<nq:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.4 or max(gaps)>3.3: continue
    angslist.append(angs)
def mdist(P,Q): return mp.sqrt(mdot(P-Q,P-Q))
def mp_collv(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    nv=mdist(v1,mp.matrix([0,0]))*mdist(v2,mp.matrix([0,0]))
    return abs(v1[0]*v2[1]-v1[1]*v2[0])/nv
res={}
for angs in angslist:
    q=[]
    for a in angs:
        am=mp.mpf(float(a))
        q.append(mp.matrix([mp.cos(am),mp.sin(am)]))
    A,B,C,D=q
    P=mp_lineX(A,C,B,D)
    E=mp_lineX(A,B,C,D)
    F=mp_lineX(A,D,B,C)
    d2=mdot(P,P)
    Q=P*(mp.mpf(1)/d2)
    iPAB=mp_incenter(P,A,B)
    iPCD=mp_incenter(P,C,D)
    iPBC=mp_incenter(P,B,C)
    iPDA=mp_incenter(P,D,A)
    T1=mp_foot(iPAB,A,B)
    T2=mp_foot(iPCD,C,D)
    cur1=mp_curvi(A,B,C,D)
    cur2=mp_curvi(C,D,A,B)
    if cur1 is None or cur2 is None:
        print('curvi fail');continue
    X1=cur1[2];X2=cur2[2]
    # 6pt concyc: circle E,Q,T1 then test T2,X1,X2
    cc=mp_ccen(E,Q,T1)
    r=mdist(E,cc)
    res.setdefault('T2_on',[]).append(abs(mdist(T2,cc)-r))
    res.setdefault('X1_on',[]).append(abs(mdist(X1,cc)-r))
    res.setdefault('X2_on',[]).append(abs(mdist(X2,cc)-r))
    res.setdefault('X1X2F_coll',[]).append(mp_collv(X1,X2,F))
for k,v in res.items():
    print(k,'worst:',mp.nstr(max(v),4))
