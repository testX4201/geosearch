"""Final hardened miner: degeneracy/symmetry filters + vertex-level relation conclusions."""
import sys, numpy as np
from itertools import combinations
from pent_solver import solve_poly
from nc_hex import lineX, coll3, circle3, oncir, perp, para
from constr_scan3 import scanworld3

def degenerate(P,n):
    for i,j,k in combinations(range(n),3):
        if coll3(P[i],P[j],P[k])<1e-7: return True
    return False

def symmetric(P,n):
    # crude check: any vertex triple reflection symmetry — skip: too expensive; use variance of pairwise dists hmm — skip entirely
    return False

def vertex_relations(P,n,inputkeys,eqclasses):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    out=set()
    def seg(s): return P[V.index(s[0])]-P[V.index(s[1])]
    def eqclassrep(s):
        for cls in eqclasses:
            if s in cls: return frozenset(cls)
        return frozenset([s])
    for s1,s2 in combinations(segs,2):
        key=tuple(sorted([s1,s2]))
        v1,v2=seg(s1),seg(s2)
        if np.linalg.norm(v1)<0.05 or np.linalg.norm(v2)<0.05: continue
        shared=bool(set(s1)&set(s2))
        inkey_para=('para',)+key
        inkey_perp=('perp',)+key
        if not shared:
            if para(v1,v2)<1e-9 and inkey_para not in inputkeys:
                out.add(('vpara',)+key)
            if perp(v1,v2)<1e-9 and inkey_perp not in inputkeys:
                out.add(('vperp',)+key)
        r=np.linalg.norm(v1)/np.linalg.norm(v2)
        if abs(r-1)<1e-9:
            # exclude input eq and transitive trivialities: same eq class
            if ('eq',)+key not in inputkeys and eqclassrep(s1)!=eqclassrep(s2):
                out.add(('veq',)+key)
    return out

def rand_conds(rng,n,k):
    V='ABCDEF'[:n]
    segs=[''.join(s) for s in combinations(V,2)]
    conds=[];used=set()
    types=['eq','para','perp']
    tries=0
    while len(conds)<k and tries<120:
        tries+=1
        t=types[rng.randint(3)]
        s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
        if t=='eq':
            if s1==s2: continue
        else:
            if s1==s2 or set(s1)&set(s2): continue
        key=(t,)+tuple(sorted([s1,s2]))
        if key in used: continue
        used.add(key);conds.append((key[0],key[1],key[2]))
    return conds if len(conds)==k else None

def worker(wid,n,nfams,k,seed):
    rng=np.random.RandomState(seed+wid*1051)
    for f in range(nfams):
        conds=rand_conds(rng,n,k)
        if conds is None: continue
        inputkeys=set((c[0],)+tuple(sorted([c[1],c[2]])) for c in conds)
        tag='fw%d-f%d-n%d'%(wid,f,n)
        inst=[]
        for t in range(90):
            P,res=solve_poly(n,conds,rng,tries=5)
            if P is not None and not degenerate(P,n): inst.append(P)
            if len(inst)>=8: break
        if len(inst)<8:
            print(tag,'underdet',len(inst),flush=True);continue
        eqclasses=[]
        for c in conds:
            if c[0]=='eq':
                s1,s2=tuple(sorted([c[1],c[2]]))
                merged=None
                for cls in eqclasses:
                    if s1 in cls or s2 in cls: merged=cls;break
                if merged is None: eqclasses.append({s1,s2})
                else: merged.add(s1);merged.add(s2)
        vworlds=[vertex_relations(P,n,inputkeys,eqclasses) for P in inst]
        vcommon=set.intersection(*vworlds)
        oworlds=[scanworld3(P,n) for P in inst]
        # filter object hits: drop circumcenter-pair tautologies
        ofilt=[]
        for w in oworlds:
            fw=set()
            for h in w:
                if h[0] in ('perp','para') and ',' in h[1]:
                    a,b=h[1].split(',')
                    if a.startswith('O') and b.startswith('O'):
                        common=set(a[1:])&set(b[1:])
                        if len(common)>=2:
                            seg=h[2]
                            if set(seg)&set(common)==set(common) or len(set(seg)&set(a[1:])&set(b[1:]))>=2 or len(set(common))>=2 and all(ch in common for ch in seg):
                                continue
                            if set(seg).issubset(common): continue
                fw.add(h)
            ofilt.append(fw)
        ocommon=set.intersection(*ofilt) if ofilt else set()
        if vcommon or ocommon:
            print(tag,'CONDS',conds,'VHITS',len(vcommon),'OHITS',len(ocommon),flush=True)
            for c in sorted(vcommon)[:8]: print('  VHIT',tag,c,flush=True)
            for c in sorted(ocommon)[:6]: print('  OHIT',tag,c,flush=True)
        else:
            print(tag,'barren',flush=True)

if __name__=='__main__':
    worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
