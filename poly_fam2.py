"""More conditional families scan round 2."""
import numpy as np
from itertools import combinations
from poly_mega import lineX, coll3, circle3, oncir, poly_from_gaps, pts
from poly_final import build_all, perp

def scan2(gen,tag,n,nworlds=6,seed0=0):
    worlds=[]
    tries=0
    while len(worlds)<nworlds and tries<6000:
        tries+=1
        rng=np.random.RandomState(tries*31+seed0)
        g=gen(rng)
        if g is None: continue
        th=poly_from_gaps(g,0.3)
        P=pts(th)
        objs=build_all(P,n)
        if len(objs)>5: worlds.append((P,objs))
    print(tag,'worlds:',len(worlds),flush=True)
    if len(worlds)<5: return
    common=sorted(set.intersection(*[set(o) for _,o in worlds]))
    V='ABCDEF'[:n]
    xkeys=[k for k in common if k.startswith('X')]
    def sharedline(k1,k2):
        s1,s2=k1[1:],k2[1:]
        return bool({s1[:2],s1[2:]}&{s2[:2],s2[2:]})
    nhits=0
    idx={c:i for i,c in enumerate(V)}
    for k1,k2 in combinations(xkeys,2):
        if sharedline(k1,k2): continue
        for vi,vj in combinations(range(n),2):
            ok=True
            for P,o in worlds:
                v1=o[k2]-o[k1];v2=P[vj]-P[vi]
                if np.linalg.norm(v1)<0.01: ok=False;break
                if perp(v1,v2)>1e-7: ok=False;break
            if ok:
                nhits+=1;print('HIT',tag,'perp',k1,k2,'⊥',V[vi]+V[vj],flush=True)
            # concyc
            ok=True
            for P,o in worlds:
                cw,rw=circle3(P[vi],o[k1],o[k2])
                if cw is None or rw<0.02 or rw>300: ok=False;break
                if min(np.linalg.norm(o[k1]-P[vi]),np.linalg.norm(o[k2]-P[vi]),np.linalg.norm(o[k1]-o[k2]))<0.01: ok=False;break
                if oncir(P[vj],cw,rw)>1e-8: ok=False;break
            if ok:
                nhits+=1;print('HIT',tag,'concyc',k1,k2,V[vi]+V[vj],flush=True)
    print(tag,'hits:',nhits,flush=True)

def gen_pent1(rng):
    """pentagon: BD=CE (g1=g3 branch hmm — BD arc g1+g2, CE arc g2+g3 — equal ⟹ g1=g3) + AB∥? hmm — pentagon AB parallel nothing — use perp: AC⊥BD hmm — hmm — constraint: -(g0+g2)... hard — use BE perp CD hmm — skip — family: BD=CE + AD=BE hmm — AD arc g0+g1+g2, BE arc g1+g2+g3 — equal ⟹ g0=g3 — combined with g1=g3: g0=g1=g3"""
    g0=0.3+rng.rand()*0.6
    g2=0.3+rng.rand()*0.6
    g4=2*np.pi-3*g0-g2
    if g4<0.3: return None
    return [g0,g0,g2,g0,g4]

def gen_hex_perp2(rng):
    """hexagon: AC⊥BD hmm constraint (thA+thC)-(thB+thD)=pi mod 2pi ⟹ -(g0+g2)=pi hmm impossible — use supplementary branch g0+g2=pi hmm — large arcs — plus AD=BE hmm"""
    g0=0.5+rng.rand()*0.7
    g2=np.pi-g0
    if g2<0.3: return None
    # AD=BE hmm — AD arc g0+g1+g2, BE arc g1+g2+g3 — equal chords ⟹ g0=g3 or supplementary
    g3=g0
    g1=0.25+rng.rand()*0.4;g4=0.25+rng.rand()*0.4
    g5=2*np.pi-(g0+g1+g2+g3+g4)
    if g5<0.2: return None
    return [g0,g1,g2,g3,g4,g5]

def gen_hex_eq3(rng):
    """hexagon: AC=BD=CE hmm — g0=g2 and g1=g3 hmm — 3 dof"""
    g0=0.3+rng.rand()*0.5;g1=0.3+rng.rand()*0.5
    g4=0.3+rng.rand()*0.5
    g5=2*np.pi-2*g0-2*g1-g4
    if g5<0.3: return None
    return [g0,g1,g0,g1,g4,g5]

if __name__=='__main__':
    scan2(gen_pent1,'pentBD=CE+AD=BE',5,seed0=51)
    scan2(gen_hex_perp2,'hexAC⊥BD+AD=BE',6,seed0=53)
    scan2(gen_hex_eq3,'hexAC=BD=CE',6,seed0=57)
