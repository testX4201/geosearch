"""Deep scan on the winning family hexAB//DE+AC=BD: all conclusion types with universality+necessity controls."""
import numpy as np
from itertools import combinations
from poly_mega import lineX, coll3, circle3, oncir, poly_from_gaps, pts
from poly_final import build_all, perp

def gen_mixed1(rng):
    for attempt in range(60):
        g0=0.25+rng.rand()*0.55;g1=0.25+rng.rand()*0.55
        g2=g0
        for br1 in (np.pi,2*np.pi):
            g3=br1-(g0+2*g1+2*g2)
            if g3<0.2 or g3>1.6: continue
            g4=0.25+rng.rand()*0.7
            g5=2*np.pi-(g0+g1+g2+g3+g4)
            if g5<0.2: continue
            return [g0,g1,g2,g3,g4,g5]
    return None

def gen_only_parallel(rng):
    for attempt in range(60):
        g0=0.25+rng.rand()*0.6;g1=0.25+rng.rand()*0.6;g2=0.25+rng.rand()*0.6
        for br1 in (np.pi,2*np.pi):
            g3=br1-(g0+2*g1+2*g2)
            if g3<0.2 or g3>1.6: continue
            g4=0.25+rng.rand()*0.7
            g5=2*np.pi-(g0+g1+g2+g3+g4)
            if g5<0.2: continue
            return [g0,g1,g2,g3,g4,g5]
    return None

def gen_only_eqdiag(rng):
    g0=0.25+rng.rand()*0.6;g1=0.25+rng.rand()*0.6
    g3=0.25+rng.rand()*0.6;g4=0.25+rng.rand()*0.7
    g2=g0
    g5=2*np.pi-(g0+g1+g2+g3+g4)
    if g5<0.2: return None
    return [g0,g1,g2,g3,g4,g5]

def collect(gen,nw,seedbase):
    worlds=[]
    tries=0
    while len(worlds)<nw and tries<4000:
        tries+=1
        rng=np.random.RandomState(tries*7+seedbase)
        g=gen(rng)
        if g is None: continue
        th=poly_from_gaps(g,0.3)
        P=pts(th)
        o=build_all(P,6)
        if len(o)>5: worlds.append((P,o))
    return worlds

def main():
    W=collect(gen_mixed1,7,100)
    print('combined worlds',len(W),flush=True)
    V='ABCDEF'
    idx={c:i for i,c in enumerate(V)}
    common=sorted(set.intersection(*[set(o) for _,o in W]))
    xkeys=[k for k in common if k.startswith('X')]
    hkeys=[k for k in common if k.startswith('H')]
    print('objects x',len(xkeys),'h',len(hkeys),flush=True)
    def sharedline(k1,k2):
        s1,s2=k1[1:],k2[1:]
        return bool({s1[:2],s1[2:]}&{s2[:2],s2[2:]})
    hits=[]
    # scan: concyc 2xobj+2v, coll 3xobj (excl shared lines), perp xobjpair-vertexpair, coll xobj with vertex pair
    for k1,k2 in combinations(xkeys,2):
        if sharedline(k1,k2): continue
        for vi,vj in combinations(range(6),2):
            # concyc k1,k2,vi,vj
            ok=True
            for P,o in W:
                cw,rw=circle3(P[vi],o[k1],o[k2])
                if cw is None or rw<0.02 or rw>300: ok=False;break
                if oncir(P[vj],cw,rw)>1e-8: ok=False;break
            if ok:
                hits.append(('concyc',k1,k2,V[vi]+V[vj]))
                print('HIT concyc',k1,k2,V[vi]+V[vj],flush=True)
        for k3 in xkeys:
            if k3<=k2: continue
            if sharedline(k1,k3) or sharedline(k2,k3): continue
            ok=True
            for P,o in W:
                if min(np.linalg.norm(o[k1]-o[k2]),np.linalg.norm(o[k2]-o[k3]),np.linalg.norm(o[k1]-o[k3]))<1e-6: ok=False;break
                if coll3(o[k1],o[k2],o[k3])>1e-7: ok=False;break
            if ok:
                hits.append(('coll3',k1,k2,k3))
                print('HIT coll3',k1,k2,k3,flush=True)
    # perp involving H objects
    for hk in hkeys:
        for vi,vj in combinations(range(6),2):
            for vk,vl in combinations(range(6),2):
                if (vk,vl)<=(vi,vj): continue
                ok=True
                for P,o in W:
                    v1=o[hk]-P[vi]  # hmm — line H-vi perp line vkvl
                    v2=P[vl]-P[vk]
                    if np.linalg.norm(v1)<1e-9: ok=False;break
                    if perp(v1,v2)>1e-8: ok=False;break
                if ok:
                    hits.append(('perpH',hk,V[vi],V[vk]+V[vl]))
                    print('HIT perpH',hk,V[vi],'perp',V[vk]+V[vl],flush=True)
    print('total hits',len(hits),flush=True)

if __name__=='__main__':
    main()
