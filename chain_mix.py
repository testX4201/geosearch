"""ISL-chain backbone with genuinely nonlinear metric couplings (area/prod/sum/ang2)."""
import sys
import numpy as np
from itertools import combinations
import gpu_miner
from gpu_miner import canonical_angle,canonical_seg,VALL

def rand_chainmix(rng,n,k):
    if n!=5 or k<4:return None
    V=VALL[:n]
    segs=[''.join(x) for x in combinations(V,2)]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2):triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples))
    # random three-segment equal-length chain on four distinct vertices; avoids overconcentrating
    # all artifacts on the fixed AB-BC-CD backbone while preserving metric anchoring.
    while True:
        p,q,r,ss4=rng.choice(len(V),size=4,replace=False)
        a,b,c,d=[V[int(x)] for x in (p,q,r,ss4)]
        e1=canonical_seg(a,b);e2=canonical_seg(b,c);e3=canonical_seg(c,d)
        if len({e1,e2,e3})==3 and len(set(e1+e2+e3))==4:break
    base=[('eq',e1,e2),('eq',e2,e3)]
    extra=[];used=set();tries=0
    want=k-2
    while len(extra)<want and tries<500:
        tries+=1
        # at most one plain angle equality; prioritize nonlinear metric coupling
        t=['area','areasum','prod','sum','ang2','perp','ang'][rng.randint(7)]
        if t=='ang' and any(c[0]=='ang' for c in extra):continue
        if t=='perp':
            s1=segs[rng.randint(len(segs))];s2=segs[rng.randint(len(segs))]
            if s1==s2 or set(s1)&set(s2):continue
            key=(t,)+tuple(sorted([s1,s2]))
            if key in used:continue
            used.add(key);extra.append((t,s1,s2))
        elif t=='area':
            tris=list(combinations(V,3));t1=tris[rng.randint(len(tris))];t2=tris[rng.randint(len(tris))]
            if t1==t2 or len(set(t1)&set(t2))>=2:continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in used:continue
            used.add(key);extra.append((t,''.join(t1),''.join(t2)))
        elif t=='areasum':
            if any(c[0]=='areasum' for c in extra):continue
            tris=list(combinations(V,3));ss=list(rng.choice(len(tris),size=4,replace=False));ss=[''.join(tris[int(x)]) for x in ss]
            key=(t,)+tuple(ss)
            if key in used:continue
            if gpu_miner.universal_area_relation([(key[1],1),(key[2],1),(key[3],-1),(key[4],-1)],n):continue
            if gpu_miner.affine_rank2_areasum(key,n):continue
            used.add(key);extra.append(key)
        elif t in ('prod','sum'):
            ss=list(rng.choice(len(segs),size=4,replace=False))
            ss=[segs[int(x)] for x in ss]
            key=(t,)+tuple(ss)
            if key in used:continue
            used.add(key);extra.append((t,)+tuple(ss))
        else:
            t1=triples[rng.randint(len(triples))];t2=triples[rng.randint(len(triples))]
            if t1==t2:continue
            def chord(tt):return ''.join(sorted(tt[0]+tt[2]))
            if chord(t1)==chord(t2):continue
            key=(t,)+tuple(sorted([t1,t2]))
            if key in used:continue
            used.add(key);extra.append((t,t1,t2))
    if len(extra)<want:return None
    conds=base+extra
    if gpu_miner.equichain_product_trivial(conds,n):return None
    if gpu_miner.angle_fan_decoys(conds,n):return None
    if gpu_miner.forced_isosceles_trapezoids(conds,n):return None
    usedv=set()
    for c in conds:
        for x in c[1:]:
            if isinstance(x,str):usedv.update(x)
    if len(usedv)<n:return None
    return conds

gpu_miner.rand_gpu_conds=rand_chainmix
if __name__=='__main__':
    gpu_miner.gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),int(sys.argv[6]) if len(sys.argv)>6 else 768)
