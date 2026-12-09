"""Structured backward-invention lane around the ISL-2019-G5 reflection mechanism.
Keeps the two circle-center anchors AF=AE, BF=BC, but heavily biases extras toward
outer C/D/E hinge couplings and interior-F angle/metric couplings rather than uniform random noise."""
import sys
from itertools import combinations
import gpu_miner,inner_miner
from gpu_miner import canonical_angle

def cangle(s):return canonical_angle(s)

def rand_struct_inner(rng):
    base=[('eq','AF','AE'),('eq','BF','BC')]
    V='ABCDEF';segs=[''.join(x) for x in combinations(V,2)]
    outer=[]
    for cen in 'CDE':
        for a,b in combinations('ABCDE'.replace(cen,''),2):
            tr=cangle(a+cen+b)
            # hinge angles should materially involve at least two of C,D,E
            if len(set(tr)&set('CDE'))>=2:outer.append(tr)
    inner=[]
    for cen in 'CDEF':
        for a,b in combinations('ABCDEF'.replace(cen,''),2):
            tr=cangle(a+cen+b)
            if 'F' in tr and len(set(tr)&set('ABCDE'))>=2:inner.append(tr)
    outer=sorted(set(outer));inner=sorted(set(inner))
    extra=[];used=set();tries=0
    # one metric hinge among the CDE triangle in about half the families
    if rng.rand()<0.55:
        hinge=[('eq','CD','DE'),('eq','CD','CE'),('eq','CE','DE')][rng.randint(3)]
        extra.append(hinge);used.add(hinge)
    target=3
    while len(extra)<target and tries<400:
        tries+=1;u=rng.rand()
        if u<0.52:
            t1=outer[rng.randint(len(outer))];t2=inner[rng.randint(len(inner))]
            typ='ang2' if rng.rand()<0.65 else 'ang'
            if t1==t2:continue
            key=(typ,)+tuple(sorted([t1,t2]))
        elif u<0.72:
            # interior-interior angular coupling, often shared-ray/half-angle structure
            t1=inner[rng.randint(len(inner))];t2=inner[rng.randint(len(inner))]
            if t1==t2:continue
            typ='ang2' if rng.rand()<0.45 else 'ang'
            key=(typ,)+tuple(sorted([t1,t2]))
        elif u<0.86:
            ss=[str(x) for x in rng.choice(segs,size=4,replace=False)]
            letters=set(''.join(ss))
            if 'F' not in letters or 'D' not in letters:continue
            typ='prod' if rng.rand()<0.65 else 'sum'
            key=(typ,)+tuple(ss)
        else:
            tris=list(combinations(V,3))
            ss=list(rng.choice(len(tris),size=4,replace=False));ss=[''.join(tris[int(x)]) for x in ss]
            letters=set(''.join(ss))
            if 'F' not in letters or len(set('CDE')&letters)<2:continue
            key=('areasum',)+tuple(ss)
            if gpu_miner.universal_area_relation([(key[1],1),(key[2],1),(key[3],-1),(key[4],-1)],6):continue
            if gpu_miner.affine_rank2_areasum(key,6):continue
        if key in used:continue
        used.add(key);extra.append(key)
    if len(extra)<target:return None
    conds=base+extra
    if gpu_miner.angle_fan_decoys(conds,5):return None
    # require at least one explicit outer C/D/E hinge beyond the anchors
    if not any('D' in ''.join(str(x) for x in c[1:]) and len(set(''.join(str(x) for x in c[1:]))&set('CE')) for c in extra):return None
    return conds

inner_miner.rand_inner_conds=rand_struct_inner
if __name__=='__main__':
    inner_miner.inner_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 512)
