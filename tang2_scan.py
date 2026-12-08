"""Pairwise tangency between constructed B-C-symmetric circles."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import circle3, coll3, colarea, oncir
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p
from tang_scan import tangency

def main():
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 5
    rng=np.random.RandomState(seed)
    worlds=[]
    tries=0
    while len(worlds)<8 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        p.pop('Kb',None)
        if len(p)>25: worlds.append(p)
    print('worlds:',len(worlds),'poolsize',len(worlds[0]),flush=True)
    p0=worlds[0]
    keys=sorted(p0)
    # enumerate symmetric circles (triples) with moderate radius in world0 — dedupe identical circles
    circs={}
    for tri in combinations(keys,3):
        if not symmetric_tuple_p(tri): continue
        if colarea(p0[tri[0]],p0[tri[1]],p0[tri[2]])<2e-3: continue
        c0,r0=circle3(p0[tri[0]],p0[tri[1]],p0[tri[2]])
        if c0 is None or r0<0.1 or r0>50: continue
        circs[tri]=(c0,r0)
    print('circles:',len(circs),flush=True)
    # dedupe: drop circles nearly identical to an earlier one
    uniq={}
    for tri,(c,r) in circs.items():
        dup=False
        for t2,(c2,r2) in uniq.items():
            if np.linalg.norm(c-c2)<1e-9 and abs(r-r2)<1e-9: dup=True;break
        if not dup: uniq[tri]=(c,r)
    print('uniq circles:',len(uniq),flush=True)
    keys2=list(uniq)
    hits=[]
    for i in range(len(keys2)):
        for j in range(i+1,len(keys2)):
            t1,t2=keys2[i],keys2[j]
            # skip pairs sharing 2+ points (coaxal-definitional)
            if len(set(t1)&set(t2))>=1: continue
            c1,r1=uniq[t1];c2,r2=uniq[t2]
            if tangency(c1,r1,c2,r2)<3e-5:
                # confirm across worlds
                rs=[]
                for w in worlds:
                    if any(k not in w for k in t1+t2): break
                    cw1,rw1=circle3(w[t1[0]],w[t1[1]],w[t1[2]])
                    cw2,rw2=circle3(w[t2[0]],w[t2[1]],w[t2[2]])
                    if cw1 is None or cw2 is None: break
                    rs.append(tangency(cw1,rw1,cw2,rw2))
                else:
                    mx=max(rs)
                    if mx<1e-8:
                        hits.append((mx,t1,t2))
                        print('TANGENT-PAIR %.1e'%mx,t1,t2,flush=True)
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
