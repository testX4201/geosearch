"""Rescan greedily minimized versions of validated hit families.

Decoy removal often reveals stronger hidden conclusions that were masked when filters
used the full, overfed condition set. This is a batch high-value lane, not a persistent child.
"""
import sys,json,collections,random
import numpy as np

def reduced_families(lane,n,maxfam=80):
    seen=set();out=[]
    rows=[]
    try:
        for line in open('validation_results.jsonl'):
            try:rows.append(json.loads(line))
            except:pass
    except:return []
    # newest first; only geometrically mixed/cyclic families in the current mandate
    for r in reversed(rows):
        if r.get('lane')!=lane:continue
        conds=[tuple(x) for x in r.get('conds',[])]
        nn=6 if r.get('tag','').endswith('-n6') else 5
        if nn!=n or not any(c[0]=='cyc4' for c in conds):continue
        res=r.get('res',{})
        if res.get('nfull',0)<4 or not res.get('relax'):continue
        exact=[i for i,z in enumerate(res['relax']) if z.get('exact')]
        if not exact:continue
        subsets=[]
        # greedy all-decoys-removed core, plus single-decoy removals
        core=[c for i,c in enumerate(conds) if i not in exact]
        if 2<=len(core)<len(conds):subsets.append(core)
        for i in exact:
            sub=[c for j,c in enumerate(conds) if j!=i]
            if len(sub)>=2:subsets.append(sub)
        for sub in subsets:
            used=set()
            for c in sub:
                for x in c[1:]:
                    if isinstance(x,str):used.update(x)
            if len(used)<nn:continue
            key=(nn,tuple(sorted(map(repr,sub))))
            if key in seen:continue
            seen.add(key);out.append((nn,sub))
            if len(out)>=maxfam:return out
    return out

def install_queue(lane,n):
    q=reduced_families(lane,n)
    print('reduced-queue',lane,n,len(q),flush=True)
    by={n:[x[1] for x in q]}
    if lane=='g':
        import circle_mix,gpu_miner
        base=gpu_miner.rand_gpu_conds
        def gen(rng,nn,k):
            if nn==n and by[n]:return [tuple(x) for x in by[n].pop(0)]
            return base(rng,nn,k)
        gpu_miner.rand_gpu_conds=gen
        return gpu_miner
    import mixed_miner
    base=mixed_miner.rand_mixed_conds
    def gen2(rng,nn,k):
        if nn==n and by[n]:return [tuple(x) for x in by[n].pop(0)]
        return base(rng,nn,k)
    mixed_miner.rand_mixed_conds=gen2
    return mixed_miner

if __name__=='__main__':
    lane=sys.argv[1];n=int(sys.argv[2]);nf=int(sys.argv[3]);seed=int(sys.argv[4]);batch=int(sys.argv[5]) if len(sys.argv)>5 else 2048
    mod=install_queue(lane,n)
    if lane=='g':mod.gpu_worker(75,n,nf,4,seed,batch)
    else:mod.tangential_worker(95,n,nf,4,seed,batch)
