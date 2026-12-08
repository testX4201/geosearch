"""Depth-3 excircle scan: cross-couplings with Xhk, Ra-derived chains, reflections."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p

def circle_second_line(P,Q,cc,r):
    if P is None or Q is None or cc is None: return None
    v=Q-P;aa=v@v
    if aa<1e-14: return None
    w=P-cc
    bb=2*w@v;cq=w@w-r*r
    disc=bb*bb-4*aa*cq
    if disc<0: return None
    sq=np.sqrt(disc)
    rts=[(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]
    rts.sort(key=lambda t:abs(t),reverse=True)
    return P+rts[0]*v

def build_depth3(A,B,C):
    p=build_depth2(A,B,C)
    # additional: reflections of I across JbJc-type chords, Ra chord intersections
    Ra=p.get('Ra')
    if Ra is not None:
        # Ra second intersections with omega9 and excircle
        Ia=p.get('Ia');N=p.get('N')
        if Ia is not None and 'Ja' in p:
            ra=np.linalg.norm(Ia-p['Ja'])
            for nm,X in [('dRaH_A',p.get('H')),('dRaO_A',p.get('O'))]:
                if X is not None:
                    z=circle_second_line(Ra,X,Ia,ra)
                    if z is not None: p[nm]=z
        if N is not None and 'Ha' in p:
            r9=np.linalg.norm(N-p['Ha'])
            for nm,X in [('dRaH_9',p.get('H')),('dRaI_9',p.get('I'))]:
                if X is not None:
                    z=circle_second_line(Ra,X,N,r9)
                    if z is not None: p[nm]=z
    # intersections of key lines: line RaH with BC, line HextIa with BC etc
    for nm,(x1,x2,y1,y2) in {
        'W1':('Ra','H','B','C'),'W2':('Ra','I','B','C'),'W3':('Hext','Ia','B','C'),
        'W4':('Ra','Hp','B','C'),'W5':('Xhk','I','B','C'),
    }.items():
        if all(k in p for k in (x1,x2)):
            z=lineX(p[x1],p[x2],p[y1],p[y2])
            if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<300: p[nm]=z
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<300}

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<12 and tries<400:
        tries+=1
        q=norm_tri(rng)
        p=build_depth3(*q)
        if len(p)>30: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    EXC_A={'Fa','Ja','Jb','Jc'}|{k for k in keys if k.endswith('_A') and (k.startswith('dFa') or k.startswith('dRa'))}
    W9={'Ha','Hb','Hc','Ma','Mb','Mc','Fa','Fe'}|{k for k in keys if k.endswith('_9') and (k.startswith('dFa') or k.startswith('dRa'))}
    OMEGA=set('ABC')
    def trivialish(qt):
        if len([k for k in qt if k in OMEGA])>=3: return True
        if len([k for k in qt if k in W9])>=3: return True
        if len([k for k in qt if k in EXC_A])>=3: return True
        return False
    # focus concyc only (coll mostly classical in this pool)
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple_p(qt): continue
        if trivialish(qt): continue
        res=resn(p0,qt)
        if res is not None and res<3e-5: cands4.append(qt)
    print('stage1 concyc:',len(cands4),flush=True)
    out4=[]
    for qt in cands4:
        rs=[]
        for w in worlds:
            if any(k not in w for k in qt): break
            r=resn(w,qt)
            if r is None: break
            rs.append(r)
        else:
            mx=max(rs)
            if mx<1e-8: out4.append(('CONCYC',mx,qt))
    print('CONFIRMED concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:35]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
