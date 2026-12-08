"""Depth-2/3 A-excircle Feuerbach scan: F_a chord intersections + extouch generation objects."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool, ninepointc, excircle_data, feuerbach_a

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

def refl(P,X,Y):
    f=foot(P,X,Y)
    if f is None: return None
    return 2*f-P

def build_depth2(A,B,C):
    p=build_feur_pool(A,B,C)
    if 'Fa' not in p or 'Ja' not in p: return p
    H=p.get('H');I=p.get('I');Ia=p.get('Ia');O=p.get('O');N=p.get('N');K=p.get('K')
    Fa=p['Fa']
    # omega_A circle: center Ia radius to Ja
    ra=np.linalg.norm(Ia-p['Ja'])
    # omega9: center N radius to Ha
    r9=np.linalg.norm(N-p['Ha'])
    # F_a chord second intersections
    chordspec=[('dFaH_A',H,ra,Ia),('dFaO_A',O,ra,Ia),('dFaI_A',I,ra,Ia)]
    for nm,X,r,c in chordspec:
        if X is not None:
            z=circle_second_line(Fa,X,c,r)
            if z is not None: p[nm]=z
    for nm,X in [('dFaH_9',H),('dFaIa_9',Ia),('dFaI_9',I),('dFaO_9',O)]:
        if X is not None:
            z=circle_second_line(Fa,X,N,r9)
            if z is not None: p[nm]=z
    # extouch triangle objects: vertices Ja (on BC), Ub (B-extouch on CA), Uc (C-extouch on AB)
    Ja=p.get('Ja');Ub=p.get('Ub');Uc=p.get('Uc')
    if Ja is not None and Ub is not None and Uc is not None:
        Hext=orthocenter(Ja,Ub,Uc)
        if Hext is not None: p['Hext']=Hext
        cext,rext=circle3(Ja,Ub,Uc)
        # excenter reflections: reflect Ia across line UbUc hmm — supervisor: refl across JbJc where Jb,Jc A-excircle touchpoints
        Jb=p.get('Jb');Jc=p.get('Jc')
        if Jb is not None and Jc is not None:
            rf=refl(Ia,Jb,Jc)
            if rf is not None: p['Ra']=rf
            # circle (Jb Hext Jc) hmm — odd but implement: circumcenter + second intersections of Hext-H/K
            c2,r2=circle3(Jb,Hext,Jc) if Hext is not None else (None,None)
            if c2 is not None:
                for nm,X in [('dXeH',H),('dXeK',K)]:
                    if X is not None:
                        z=circle_second_line(Hext,X,c2,r2)
                        if z is not None: p[nm]=z
        # Humpty analog of extouch triangle: foot of Hext on median from Ja
        Mxt=(Ub+Uc)/2
        if Hext is not None:
            hp=foot(Hext,Mxt,Ja)
            if hp is not None: p['Pext']=hp
    # Xhk = HK ∩ (BHC)
    if H is not None and K is not None:
        cBHC,rBHC=circle3(B,H,C)
        if cBHC is not None:
            z=circle_second_line(H,K,cBHC,rBHC)
            if z is not None: p['Xhk']=z
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<300}

def symmetric_tuple_p(tup):
    def swap(k):
        m={'B':'C','C':'B','Hb':'Hc','Hc':'Hb','Mb':'Mc','Mc':'Mb','Jb':'Jc','Jc':'Jb','Ub':'Uc','Uc':'Ub','Ib':'Ic','Ic':'Ib'}
        return m.get(k,k)
    return tuple(sorted(swap(k) for k in tup))==tuple(sorted(tup))

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<12 and tries<400:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        if len(p)>25: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    # coincidence detection
    coinc=[]
    for i,x in enumerate(keys):
        for y in keys[i+1:]:
            if np.linalg.norm(p0[x]-p0[y])<1e-9: coinc.append((x,y))
    if coinc: print('COINCIDENCES:',coinc,flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    # object classification for triviality filtering
    NINEPT={'Ha','Hb','Hc','Ma','Mb','Mc','Fa','Fe'}
    EXC_A={'Fa','Ja','Jb','Jc'}  # on omega_A
    OMEGA={'A','B','C'}|{k for k in keys if k.endswith('_A') and k.startswith('dFa')}
    W9=NINEPT|{k for k in keys if k.endswith('_9') and k.startswith('dFa')}
    def trivialish(qt):
        if len([k for k in qt if k in OMEGA])>=3: return True
        if len([k for k in qt if k in W9])>=3: return True
        if len([k for k in qt if k in EXC_A])>=3: return True
        return False
    # coll scan
    out=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    print('stage1 coll:',len(cands),flush=True)
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # concyc scan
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
    for h in sorted(out4,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    # perp scan
    def perp(p,tri):
        x,y,z=[p[k] for k in tri]
        v1=x-y;v2=z-y
        n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
        if n1<1e-9 or n2<1e-9: return 9.0
        return abs(v1@v2)/(n1*n2)
    ph=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        r=perp(p0,tri)
        if r<3e-5:
            rs=[]
            for w in worlds:
                if any(k not in w for k in tri): break
                rs.append(perp(w,tri))
            else:
                if max(rs)<1e-9: ph.append((max(rs),tri))
    print('CONFIRMED perp:',len(ph),flush=True)
    for h in sorted(ph)[:20]: print('PERP %.1e'%h[0],h[1],flush=True)

if __name__=='__main__':
    main()
