"""Targeted ISL-G1-backbone miner: AB=BC=CD plus two coupled angle equalities."""
import sys
import numpy as np
from itertools import combinations
import gpu_miner
from gpu_miner import canonical_angle,canonical_seg,VALL

def valid_angle_pair(t1,t2):
    if t1==t2:return False
    def chord(t):return ''.join(sorted(t[0]+t[2]))
    if chord(t1)==chord(t2):return False
    u,v=t1[1],t2[1]
    if u!=v:
        uv=canonical_seg(u,v)
        rr1=[canonical_seg(t1[1],t1[0]),canonical_seg(t1[1],t1[2])]
        rr2=[canonical_seg(t2[1],t2[0]),canonical_seg(t2[1],t2[2])]
        if uv in rr1 and uv in rr2:return False
    if len(set(t1+t2))==3 and u!=v:return False
    return True

def rand_chain(rng,n,k):
    if n!=5:return None
    V=VALL[:n]
    triples=[]
    for b in V:
        others=[x for x in V if x!=b]
        for a,c in combinations(others,2):triples.append(canonical_angle(a+b+c))
    triples=sorted(set(triples))
    pairs=[]
    # sample until two distinct valid angle pair keys
    out=[]
    tries=0
    while len(out)<2 and tries<500:
        tries+=1
        t1=triples[rng.randint(len(triples))];t2=triples[rng.randint(len(triples))]
        if not valid_angle_pair(t1,t2):continue
        key=tuple(sorted([t1,t2]))
        if key in out:continue
        out.append(key)
    if len(out)<2:return None
    conds=[('eq','AB','BC'),('eq','BC','CD')]+[('ang',x[0],x[1]) for x in out]
    if gpu_miner.angle_fan_decoys(conds,n):return None
    return conds

gpu_miner.rand_gpu_conds=rand_chain
if __name__=='__main__':
    gpu_miner.gpu_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]))
