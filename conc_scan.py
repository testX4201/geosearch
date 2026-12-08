"""3-line concurrency scan: pairs of lines through pool points concurring with classical lines."""
import numpy as np
from itertools import combinations
import sys
from tri_scan import coll3, colarea, lineX
from tri_mix_scan import norm_tri
from feur2_scan import build_depth2, symmetric_tuple_p

def main():
    rng=np.random.RandomState(5)
    worlds=[]
    tries=0
    while len(worlds)<7 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_depth2(*q)
        p.pop('Kb',None)
        if len(p)>25: worlds.append(p)
    p0=worlds[0]
    keys=sorted(p0)
    print('worlds:',len(worlds),'keys',len(keys),flush=True)
    # classical test lines: OH, OI, AI, OK, AIa
    tl0={}
    for nm,(x,y) in {'OH':('O','H'),'OI':('O','I'),'AI':('A','I'),'OK':('O','K'),'HG':('H','G')}.items():
        if x in p0 and y in p0: tl0[nm]=(x,y)
    # scan: for each pair of disjoint point-pairs (lines), compute intersection X, test on classical line
    pairs=[(a,b) for a,b in combinations(keys,2) if colarea(p0[a],p0[b],p0[b]+np.array([1.,0.])) is not None]
    hits=[]
    pl=list(combinations(keys,2))
    for i in range(len(pl)):
        a,b=pl[i]
        for j in range(i+1,len(pl)):
            c,d=pl[j]
            if len({a,b,c,d})<4: continue
            X=lineX(p0[a],p0[b],p0[c],p0[d])
            if X is None: continue
            if np.linalg.norm(X)>1e6: continue
            if any(np.linalg.norm(X-p0[k])<1e-8 for k in keys): continue
            for nm,(x,y) in tl0.items():
                if coll3(X,p0[x],p0[y])<1e-9:
                    # reject if any defining point already on the classical line (trivial incidence)
                    if any(coll3(p0[k],p0[x],p0[y])<1e-9 for k in (a,b,c,d)): continue
                    # confirm across worlds
                    ok=True
                    for w in worlds[1:]:
                        Xw=lineX(w[a],w[b],w[c],w[d])
                        if Xw is None or coll3(Xw,w[x],w[y])>1e-8: ok=False;break
                    if ok:
                        key=(nm,a,b,c,d)
                        hits.append(key)
                        print('CONC',nm,a+','+b,'x',c+','+d,flush=True)
                    break
    print('hits:',len(hits),flush=True)

if __name__=='__main__':
    main()
