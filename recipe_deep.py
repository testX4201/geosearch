"""Deep object scan: build full recipe object set for unmined pairs, scan ALL incidences among them."""
import numpy as np
import sys
from itertools import combinations
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool
from recipe_scan import build_recipe

def main():
    rng=np.random.RandomState(31)
    pairs=[('N','G'),('G','N'),('N','O'),('O','N'),('N','H'),('H','N'),('N','K'),('K','N'),('G','O'),('O','G'),('N','I'),('G','H')]
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        worlds.append((q,p))
    print('worlds:',len(worlds),flush=True)
    base_keys=['A','B','C','H','I','O','G','K','N','Ma','Mb','Mc','Ha','Hb','Hc']
    for dn,en in pairs:
        bs=[]
        for q,p in worlds:
            if dn not in p or en not in p: break
            b=build_recipe(q[0],q[1],q[2],p[dn],p[en])
            if b is None or len(b)<8: break
            # merge pool base points
            full={k:p[k] for k in base_keys if k in p}
            full.update(b)
            full[dn]=p[dn];full[en]=p[en]
            bs.append(full)
        if len(bs)<len(worlds): 
            print(dn+en,'incomplete');continue
        b0=bs[0]
        keys=sorted(b0)
        hits=[]
        # scan collinear triples with at least 2 recipe objects hmm — scan all triples containing constructed objects
        constructed=[k for k in keys if k not in base_keys and k not in (dn,en)]
        tested=0
        for tri in combinations(keys,3):
            ncon=sum(1 for k in tri if k in constructed)
            if ncon<2: continue
            if colarea(b0[tri[0]],b0[tri[1]],b0[tri[2]])<1e-7: continue
            if coll3(b0[tri[0]],b0[tri[1]],b0[tri[2]])<1e-9:
                tested+=1
                ok=True
                for b in bs[1:]:
                    if any(k not in b for k in tri): ok=False;break
                    if coll3(b[tri[0]],b[tri[1]],b[tri[2]])>1e-8: ok=False;break
                if ok:
                    hits.append(('coll',tri))
                    print('COLL',dn,en,tri,flush=True)
        for qt in combinations(keys,4):
            ncon=sum(1 for k in qt if k in constructed)
            if ncon<2: continue
            if colarea(b0[qt[0]],b0[qt[1]],b0[qt[2]])<1e-4: continue
            c0,r0=circle3(b0[qt[0]],b0[qt[1]],b0[qt[2]])
            if c0 is None or r0<0.05 or r0>200: continue
            if oncir(b0[qt[3]],c0,r0)<1e-9:
                ok=True
                for b in bs[1:]:
                    if any(k not in b for k in qt): ok=False;break
                    cw,rw=circle3(b[qt[0]],b[qt[1]],b[qt[2]])
                    if cw is None or oncir(b[qt[3]],cw,rw)>1e-8: ok=False;break
                if ok:
                    hits.append(('concyc',qt))
                    print('CONCYC',dn,en,qt,flush=True)
        print(dn+en,'done hits',len(hits),flush=True)

if __name__=='__main__':
    main()
