"""A-excircle Feuerbach lane: F_a, extouch points, excenter-orthic couplings, B-C-symmetric."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX, foot, incenter, excenter, orthocenter, symmedian_pt
from tri_mix_scan import norm_tri

def centroid(A,B,C): return (A+B+C)/3
def ninepointc(A,B,C): return orthocenter(A,B,C)/2

def excircle_data(A,B,C):
    a=np.linalg.norm(C-B);b=np.linalg.norm(A-C);c=np.linalg.norm(B-A)
    s=(a+b+c)/2
    ra=np.sqrt(s*(s-b)*(s-c)/(s-a)) if s>a else None  # hmm — r_a = area/(s-a)
    # area via cross
    ar=abs(np.cross(B-A,C-A))/2
    ra=ar/(s-a)
    Ia=excenter(A,B,C,'A')
    # extouch point on BC: distances BJa = s-c hmm actually A-excircle touchpoint on BC: BJ = s-c? standard: the A-extouch point Ta' on BC satisfies BTa' = s-c, CTa'=s-b hmm — verify numerically instead: foot of Ia on BC
    Ja=foot(Ia,B,C)
    # touchpoints on lines AB, AC (extensions)
    JaB=foot(Ia,A,B)
    JaC=foot(Ia,A,C)
    return Ia,ra,Ja,JaB,JaC

def feuerbach_a(A,B,C):
    N=ninepointc(A,B,C)
    H=orthocenter(A,B,C)
    fB=foot(H,B,C)
    r9=np.linalg.norm(N-fB)
    Ia,ra,Ja,JaB,JaC=excircle_data(A,B,C)
    # excircle tangent externally to w9: F_a on segment-ish line N->Ia at distance r9 from N
    v=Ia-N
    d=np.linalg.norm(v)
    if d<1e-12: return None
    return N+r9*v/d

def humpty(A,B,C):
    # A-Humpty: foot of H on median AMa
    H=orthocenter(A,B,C)
    Ma=(B+C)/2
    return foot(H,Ma,A)

def build_feur_pool(A,B,C):
    p={'A':A,'B':B,'C':C}
    H=orthocenter(A,B,C)
    I=incenter(A,B,C)
    Ia,Ib,Ic=excenter(A,B,C,'A'),excenter(A,B,C,'B'),excenter(A,B,C,'C')
    for nm,x in [('H',H),('I',I),('Ia',Ia),('Ib',Ib),('Ic',Ic),('O',np.array([0.0,0.0])),('G',centroid(A,B,C)),('N',ninepointc(A,B,C)),('K',symmedian_pt(A,B,C))]:
        if x is not None: p[nm]=x
    # feet of altitudes
    for nm,fr in [('Ha',(H,B,C)),('Hb',(H,A,C)),('Hc',(H,A,B))]:
        f=foot(*fr)
        if f is not None: p[nm]=f
    # midpoints
    p['Ma']=(B+C)/2;p['Mb']=(A+C)/2;p['Mc']=(A+B)/2
    # excircle data
    try:
        Ia2,ra,Ja,JaB,JaC=excircle_data(A,B,C)
        if Ja is not None: p['Ja']=Ja
        if JaB is not None: p['Jb']=JaB  # touchpoint on line AB
        if JaC is not None: p['Jc']=JaC
    except Exception: pass
    # B,C excircle touchpoints on CA,AB resp. (B-C-paired objects)
    Ib2=excenter(A,B,C,'B');Ic2=excenter(A,B,C,'C')
    if Ib2 is not None:
        f=foot(Ib2,A,C)
        if f is not None: p['Kb']=f  # B-excircle touchpoint on CA hmm naming: use 'Ub'
        f2=foot(Ib2,B,C)
    if Ic2 is not None:
        f=foot(Ic2,A,B)
        if f is not None: p['Uc']=f
    if Ib2 is not None:
        f=foot(Ib2,A,C)
        if f is not None: p['Ub']=f
    # Feuerbach points
    Fa=feuerbach_a(A,B,C)
    if Fa is not None: p['Fa']=Fa
    # Feuerbach incircle point Fe (for coupling)
    N=ninepointc(A,B,C)
    r9=np.linalg.norm(N-p['Ha'])
    v=I-N
    d=np.linalg.norm(v)
    if d>1e-12:
        # incircle tangent internally: Fe on line NI at distance r9 toward I? internal tangency — same direction
        p['Fe']=N+r9*v/d
    # Humpty
    hp=humpty(A,B,C)
    if hp is not None: p['Hp']=hp
    # second intersections: line FaH, FaI with omega? and key circle chains
    def second_inter(P,Q):
        if P is None or Q is None: return None
        v=Q-P;aa=v@v
        if aa<1e-14: return None
        bb=2*P@v;cc=P@P-1
        disc=bb*bb-4*aa*cc
        if disc<0: return None
        sq=np.sqrt(disc)
        for t in [(-bb+sq)/(2*aa),(-bb-sq)/(2*aa)]:
            if abs(t)>1e-8: return P+t*v
        return None
    # depth-2: intersections of lines connecting Feuerbach/extouch with centers
    # circle chains: (FaBC),(FaHbHc),(JaBc?) etc — points on circles rather than raw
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
        p=build_feur_pool(*q)
        if len(p)>20: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    # coincidence dedupe check on world0
    for i,x in enumerate(keys):
        for y in keys[i+1:]:
            if np.linalg.norm(p0[x]-p0[y])<1e-9:
                print('COINCIDENCE:',x,y,flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    def onomega(k): return k in set('ABC')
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
        if len([k for k in qt if onomega(k)])>=3: continue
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
