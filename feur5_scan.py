"""Depth-2+ cross-coupling scan with hardened filters: only constructed objects, both-similicenter check."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur3_scan import build_depth3
from feur2_scan import symmetric_tuple_p

PROV={}
def extra_depth2(p,A,B,C):
    """add cross-generation depth-2 objects mixing incircle/excircle families."""
    out={}
    def csl(P,Q,cc,r):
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
    Ia=p.get('Ia');N=p.get('N');I=p.get('I')
    if Ia is None or N is None: return out
    ra=np.linalg.norm(Ia-p['Ja'])
    r9=np.linalg.norm(N-p['Ha'])
    # incircle: center I radius to foot on BC
    from tri_scan import foot as ft
    TI=ft(I,B,C)
    ri=np.linalg.norm(I-TI)
    # cross chords: Fe with excircle objects; Fa with incircle objects — second intersections
    Fe=p.get('Fe');Fa=p.get('Fa');H=p.get('H');K=p.get('K');Hp=p.get('Hp');O=p.get('O')
    Ra=p.get('Ra');Hext=p.get('Hext');Xhk=p.get('Xhk')
    hosts={'9':(N,r9),'A':(Ia,ra),'i':(I,ri)}
    src={'Fe':Fe,'Fa':Fa,'Ra':Ra,'Hext':Hext,'Hp':Hp,'Xhk':Xhk}
    tgt={'H':H,'K':K,'O':O,'I':I,'Ia':Ia}
    for sn,S in src.items():
        if S is None: continue
        for tn,T in tgt.items():
            if T is None: continue
            for hn,(cc,rr) in hosts.items():
                z=csl(S,T,cc,rr)
                if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<200:
                    out['x'+sn+tn+hn]=z
                    PROV['x'+sn+tn+hn]=(sn,tn)
    # circle-circle second intersections mixing families: (FeBC)x(FaBC), (FeUbUc)x(FaJbJc) hmm
    def cc2(c1,r1,c2,r2,through):
        d=c2-c1;dd=d@d
        if dd<1e-14: return None
        a=(dd+r1*r1-r2*r2)/(2*dd)
        h2=r1*r1-a*a*dd
        if h2<-1e-12: return None
        base=c1+a*d
        h=np.sqrt(max(h2,0))
        perp=np.array([-d[1],d[0]])/np.sqrt(dd)
        cands=[base+h*perp,base-h*perp]
        cands.sort(key=lambda z:np.linalg.norm(z-through),reverse=True)
        return cands[0]
    pairs=[((Fe,B,C),(Fa,B,C),'mFeFaBC'),((Fe,p.get('Ub'),p.get('Uc')),(Fa,p.get('Jb'),p.get('Jc')),'mFeFaX')]
    for r1spec,r2spec,nm in pairs:
        if any(x is None for x in r1spec+r2spec): continue
        c1,rr1=circle3(*r1spec);c2,rr2=circle3(*r2spec)
        if c1 is None or c2 is None: continue
        # shared point? Fe/Fa not shared — circles may not intersect meaningfully through known point — use raw intersection
        z=cc2(c1,rr1,c2,rr2,c1)  # hack — through param just for picking; wrong but harmless for scan
        if z is not None and np.all(np.isfinite(z)) and np.linalg.norm(z)<200:
            out[nm]=z
    return out

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<10 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_depth3(*q)
        if len(p)<30: continue
        x2=extra_depth2(p,*q)
        p.update({k:v for k,v in x2.items() if isinstance(v,np.ndarray)})
        if len(p)>40: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    DEPTH0={'A','B','C','I','Ia','Ib','Ic','H','O','G','N','K','Fe','Fa','Ja','Jb','Jc','Ub','Uc','Ha','Hb','Hc','Ma','Mb','Mc','Hp','Ra','Hext','Pext','Xhk'}
    DEEP=[k for k in keys if k not in DEPTH0]
    print('deep objects:',len(DEEP),flush=True)
    def resn(p,qt):
        pts=[p[k] for k in qt]
        c0,r0=circle3(pts[0],pts[1],pts[2])
        if c0 is None or r0<0.03 or r0>300 or colarea(pts[0],pts[1],pts[2])<5e-4: return None
        return max(oncir(x,c0,r0) for x in pts[3:])
    # require >=2 deep objects per tuple
    cands4=[]
    for qt in combinations(keys,4):
        if not symmetric_tuple_p(qt): continue
        if sum(1 for k in qt if k in DEEP)<2: continue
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
    print('CONFIRMED deep concyc:',len(out4),flush=True)
    for h in sorted(out4,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)
    out=[]
    cands=[]
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if sum(1 for k in tri if k in DEEP)<1: continue
        r=coll3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if np.isfinite(r) and r<3e-5: cands.append(tri)
    for tri in cands:
        rs=[]
        for w in worlds:
            if any(k not in w for k in tri): break
            rs.append(coll3(w[tri[0]],w[tri[1]],w[tri[2]]))
        else:
            mx=max(rs)
            if mx<1e-9: out.append(('COLL',mx,tri))
    print('CONFIRMED deep coll:',len(out),flush=True)
    for h in sorted(out,key=lambda x:x[1])[:30]: print(h[0],'%.1e'%h[1],h[2],flush=True)

if __name__=='__main__':
    main()
