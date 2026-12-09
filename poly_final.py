"""Final polygon scan round: perpendicularity/equality/concurrency conclusions, mixed condition families."""
import numpy as np
from itertools import combinations
from poly_mega import lineX, coll3, circle3, oncir, poly_from_gaps, pts

def perp(u,v):
    return abs(u@v)/(np.linalg.norm(u)*np.linalg.norm(v)+1e-30)

def build_all(P,n):
    o={}
    V='ABCDEF'[:n]
    diags=[]
    for i in range(n):
        for j in range(i+2,n):
            if i==0 and j==n-1: continue
            diags.append((i,j))
    sides=[(i,(i+1)%n) for i in range(n)]
    alllines=diags+sides
    for a in range(len(alllines)):
        for b in range(a+1,len(alllines)):
            i,j=alllines[a];k,l=alllines[b]
            if len({i,j,k,l})<4: continue
            X=lineX(P[i],P[j],P[k],P[l])
            if X is not None and np.linalg.norm(X)<1e5:
                o['X'+V[i]+V[j]+V[k]+V[l]]=X
    for i in range(n):
        tri=(i,(i+1)%n,(i+2)%n)
        c,r=circle3(P[tri[0]],P[tri[1]],P[tri[2]])
        if c is not None:
            o['H'+V[tri[0]]+V[tri[1]]+V[tri[2]]]=P[tri[0]]+P[tri[1]]+P[tri[2]]-2*c
    return o

def scan(gen,tag,n,nworlds=6,seed0=0):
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
    idx={c:i for i,c in enumerate(V)}
    nhits=0
    # perpendicularity: line through 2 objects perp to line through 2 vertices, or object-vertex line perp another
    xkeys=[k for k in common if k.startswith('X')]
    def sharedline(k1,k2):
        s1,s2=k1[1:],k2[1:]
        return bool({s1[:2],s1[2:]}&{s2[:2],s2[2:]})
    for k1,k2 in combinations(xkeys,2):
        if sharedline(k1,k2): continue
        dk1k2=None
        for vi,vj in combinations(range(n),2):
            ok=True
            for t in range(len(worlds)):
                P=worlds[t][0];o=worlds[t][1]
                v1=o[k2]-o[k1];v2=P[vj]-P[vi]
                if np.linalg.norm(v1)<1e-9: ok=False;break
                if perp(v1,v2)>1e-7: ok=False;break
            if ok:
                nhits+=1;print('HIT',tag,'perp',k1,k2,'⊥',V[vi]+V[vj],flush=True)
    # equal lengths: |obj-obj| == |vertex-vertex| hmm — scan object-pair distances equal across objects
    # concurrency: lines (object,vertex) through a common object? skip
    # coll object+vertex with exclusion, and col3obj excluding shared lines
    for k1,k2,k3 in combinations(xkeys,3):
        if sharedline(k1,k2) or sharedline(k2,k3) or sharedline(k1,k3): continue
        ok=True
        for t in range(len(worlds)):
            o=worlds[t][1]
            if min(np.linalg.norm(o[k1]-o[k2]),np.linalg.norm(o[k2]-o[k3]),np.linalg.norm(o[k1]-o[k3]))<1e-6: ok=False;break
            if coll3(o[k1],o[k2],o[k3])>1e-7: ok=False;break
        if ok:
            # pascal universal-triviality control: test on random hexagon
            rng2=np.random.RandomState(999)
            thr=np.sort(rng2.rand(n)*2*np.pi)
            Pr=np.stack([np.cos(thr),np.sin(thr)],axis=1)
            objsr=build_all(Pr,n)
            if all(k in objsr for k in (k1,k2,k3)):
                if coll3(objsr[k1],objsr[k2],objsr[k3])<1e-8: continue  # universal — dead
            nhits+=1;print('HIT',tag,'coll3obj',k1,k2,k3,flush=True)
    print(tag,'hits:',nhits,flush=True)

def gen_mixed1(rng):
    """hexagon ABCDEF: AB∥DE + AC=BD hmm — g0+2g1+2g2+g3=pi or 2pi; g0=g1 hmm (AC=BD branch g0=g2 hmm recompute:
    AC arc g0+g1, BD arc g1+g2 — equal ⟹ g0=g2). combine"""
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

def gen_pent_perp(rng):
    """pentagon with AC ⊥ BD: angle between chords = half-sum of arcs — linear constraint.
    angle between chord AC and BD hmm — direction of chord ij = (thi+thj)/2+pi/2.
    perpendicular ⟺ (thA+thC)-(thB+thD) = pi mod pi.
    thA+thC-thB-thD = (2ph)+(2ph+2g0+g1) - (ph+g0) - (ph+2g0+2g1+g2) hmm — compute numerically instead:
    use angles directly — parametrize by choosing gaps then twisting — simpler: sample gaps, then
    apply the constraint on g3 or g4: constraint linear in gaps. derive: thA=ph; thB=ph+g0; thC=ph+g0+g1; thD=ph+g0+g1+g2
    thA+thC-thB-thD = ph+(ph+g0+g1)-(ph+g0)-(ph+g0+g1+g2) = -g0-g2 hmm — wait let me just: = thA+thC-thB-thD = (0)+( g0+g1)-(g0)-(g0+g1+g2) hmm dropping ph — = g0+g1-g0-g0-g1-g2 = -g0-g2.
    perpendicular ⟺ -g0-g2 = ±pi mod pi hmm — impossible for small positive gaps! use mod: g0+g2 = pi impossible-ish — too big. so instead supplementary: chord direction diff = pi/2 mod pi ⟺ g0+g2=pi/2 hmm hmm — actually perpendicular ⟺ difference of direction angles = pi/2 mod pi — direction diff = (sum diff)/2 — so (thA+thC-thB-thD)/2 = pi/2 mod pi ⟹ thA+thC-thB-thD = pi mod 2pi — negative — hmm — |g0+g2| can't reach pi. USE supplementary branches: -(g0+g2) ≡ pi (mod 2pi) impossible — hmm — conclusion: perpendicularity of AC,BD can't happen for convex pentagon with these orientations? hmm — actually chords can be perpendicular — the direction-angle formula mod pi — difference = pi/2 mod pi — (sum diff)/2 = pi/2 mod pi ⟹ sum diff = pi mod 2pi — sum diff negative small — hmm — add 2pi: 2pi-(g0+g2) = pi ⟹ g0+g2 = pi — same. hmm — arcs for perpendicular chords must reach pi/2-ish scale — allow larger gaps."""
    g0=0.6+rng.rand()*0.9;g2=0.6+rng.rand()*0.9
    if abs(g0+g2-np.pi)>0.02: return None  # nearly exact — hmm — need EXACT
    g2=np.pi-g0
    if g2<0.3: return None
    g1=0.25+rng.rand()*0.5;g3=0.25+rng.rand()*0.5
    g4=2*np.pi-(g0+g1+g2+g3)
    if g4<0.25: return None
    return [g0,g1,g2,g3,g4]

if __name__=='__main__':
    scan(gen_mixed1,'hexAB∥DE+AC=BD',6,seed0=41)
    scan(gen_pent_perp,'pentAC⊥BD',5,seed0=43)
