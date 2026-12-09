"""Free interior-point pentagon miner: all six points coupled by nonlinear conditions."""
import sys
import numpy as np
from itertools import combinations
import gpu_miner
from gpu_miner import canonical_angle,VALL
import inner_miner

def rand_free_inner(rng):
    V='ABCDEF';segs=[''.join(x) for x in combinations(V,2)]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2):triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples));tris=list(combinations(V,3))
    out=[];used=set();tries=0;target=4+(rng.rand()<0.35)
    while len(out)<target and tries<700:
        tries+=1
        t=['ang2','ang2','area','areasum','prod','prod3','prod3','sum','perp','eq'][rng.randint(10)]
        if t=='eq' and any(c[0]=='eq' for c in out):continue
        if t=='prod' and any(c[0]=='prod' for c in out):continue
        if t=='prod3' and any(c[0]=='prod3' for c in out):continue
        if t=='sum' and any(c[0]=='sum' for c in out):continue
        if t=='areasum' and any(c[0]=='areasum' for c in out):continue
        if sum(('F' in ''.join(x for x in c[1:] if isinstance(x,str))) for c in out)>=3 and t not in ('ang','ang2'):continue
        if t in ('eq','perp'):
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2 or (t=='perp' and set(s1)&set(s2)):continue
            key=(t,)+tuple(sorted([s1,s2]))
            if key in used:continue
            used.add(key);out.append((t,s1,s2))
        elif t=='area':
            t1=tris[rng.randint(len(tris))];t2=tris[rng.randint(len(tris))]
            if t1==t2 or len(set(t1)&set(t2))>=2:continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in used:continue
            used.add(key);out.append((t,''.join(t1),''.join(t2)))
        elif t=='areasum':
            ss=list(rng.choice(len(tris),size=4,replace=False));ss=[''.join(tris[int(x)]) for x in ss]
            if len(set(''.join(ss)))<5:continue
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);out.append(key)
        elif t=='prod3':
            ss=list(rng.choice(len(segs),size=6,replace=False));ss=[segs[int(x)] for x in ss]
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);out.append((t,)+tuple(ss))
        elif t in ('prod','sum'):
            ss=list(rng.choice(len(segs),size=4,replace=False));ss=[segs[int(x)] for x in ss]
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);out.append((t,)+tuple(ss))
        else:
            t1=triples[rng.randint(len(triples))];t2=triples[rng.randint(len(triples))]
            if t1==t2:continue
            def chord(tt):return ''.join(sorted(tt[0]+tt[2]))
            if chord(t1)==chord(t2):continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in used:continue
            used.add(key);out.append((t,t1,t2))
    if len(out)<target:return None
    # require all five hull vertices and F materially represented; F in at least two constraints
    cntF=sum(any(isinstance(x,str) and 'F' in x for x in c[1:]) for c in out)
    if cntF<2:return None
    usedv=set()
    for c in out:
        for x in c[1:]:
            if isinstance(x,str):usedv.update(x)
    if len(usedv)<6:return None
    if any(c[0]=='areasum' and gpu_miner.universal_area_relation([(c[1],1),(c[2],1),(c[3],-1),(c[4],-1)],6) for c in out):return None
    return out

inner_miner.rand_inner_conds=lambda rng:rand_free_inner(rng)
if __name__=='__main__':
    inner_miner.inner_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 512)
