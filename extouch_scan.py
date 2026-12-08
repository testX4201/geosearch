"""Extouch-triangle cevian/Miquel chains: Lane-P construction inside triangle JaUbUc."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2

def centroid(A,B,C): return (A+B+C)/3

def build_extouch_pool(A,B,C):
    base=build_depth2(A,B,C)
    Ja=base.get('Ja');Ub=base.get('Ub');Uc=base.get('Uc')
    if Ja is None or Ub is None or Uc is None: return None
    p={}
    # extouch triangle as host: relabel vertices for symmetric_tuple compatibility:
    # 'A'-role = Ja (fixed under BC swap), 'B'-role = Ub, 'C'-role = Uc
    p['A']=Ja;p['B']=Ub;p['C']=Uc
    p['A0']=A;p['B0']=B;p['C0']=C  # original vertices as depth objects
    # centers of extouch triangle
    try:
        p['I']=incenter(Ja,Ub,Uc)
    except Exception: pass
    H=orthocenter(Ja,Ub,Uc)
    if H is not None: p['H']=H
    p['G']=centroid(Ja,Ub,Uc)
    p['O']=None
    cext,rext=circle3(Ja,Ub,Uc)
    if cext is not None: p['O']=cext
    K=symmedian_pt(Ja,Ub,Uc)
    if K is not None: p['K']=K
    # key ABC objects for cross-coupling
    for nm in ['I0','H0','Fa','Fe','Ra','Ia','N0','Hp']:
        pass
    H0=orthocenter(A,B,C)
    if H0 is not None: p['H0']=H0
    I0=incenter(A,B,C)
    if I0 is not None: p['I0']=I0
    if 'Fa' in base: p['Fa']=base['Fa']
    if 'Fe' in base: p['Fe']=base['Fe']
    if 'Ra' in base: p['Ra']=base['Ra']
    if 'Ia' in base: p['Ia']=base['Ia']
    if 'Hp' in base: p['Hp']=base['Hp']
    if 'N' in base: p['N0']=base['N']
    p.pop('O',None) if p.get('O') is None else None
    # Lane-P cevian mirror pairs in extouch triangle with center Pv
    # use incenter-of-extouch hmm or H — pick several centers — scan over drivers
    drivers={}
    for dn,P in [('i',p.get('I')),('h',H),('g',p['G'])]:
        if P is None: continue
        # cevians from B-role Ub through P to sides: E = UbP ∩ JaUc hmm — strictly: E = BvP ∩ AvCv, F = CvP ∩ AvBv
        E=lineX(Ub,P,Ja,Uc)
        F=lineX(Uc,P,Ja,Ub)
        if E is not None: p['E'+dn]=E
        if F is not None: p['F'+dn]=F
        # Miquel-ish: circles (JaEF), second intersections
        if E is not None and F is not None:
            c1,r1=circle3(Ja,E,F)
            if c1 is not None:
                # second intersection of cevian-driver line JaP with (JaEF)
                def csl(Pp,Qq,cc,r):
                    v=Qq-Pp;aa=v@v
                    if aa<1e-14: return None
                    w=Pp-cc
                    bb=2*w@v;cq=w@w-r*r
                    disc=bb*bb-4*aa*cq
                    if disc<0: return None
                    sq=np.sqrt(disc)
                    rts=[(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]
                    rts.sort(key=lambda t:abs(t),reverse=True)
                    return Pp+rts[0]*v
                x=csl(Ja,P,c1,r1)
                if x is not None: p['X'+dn]=x
            # cross chords
            z=lineX(Ub,F,Uc,E)
            if z is not None: p['Z'+dn]=z
            z2=lineX(E,F,Ub,Uc)
            if z2 is not None: p['W'+dn]=z2
    return {k:v for k,v in p.items() if isinstance(v,np.ndarray) and v.shape==(2,) and np.all(np.isfinite(v)) and np.linalg.norm(v)<300}

def symmetric_tuple2(tup):
    def swap(k):
        # swap Ub<->Uc roles: B<->C, E<->F per driver, plus original B0<->C0
        m={'B':'C','C':'B','B0':'C0','C0':'B0'}
        for dn in 'ihg':
            m['E'+dn]='F'+dn;m['F'+dn]='E'+dn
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
        p=build_extouch_pool(*q)
        if p and len(p)>18: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    # coincidence check
    for i,x in enumerate(keys):
        for y in keys[i+1:]:
            if np.linalg.norm(p0[x]-p0[y])<1e-9: print('COINC:',x,y,flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    out=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple2(tri): continue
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
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple2(qt): continue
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

if __name__=='__main__':
    main()
