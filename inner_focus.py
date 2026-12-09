"""Focused anchored-interior lane: rejection-sample the generic anchored generator for
families with at least one outer C/D/E hinge coupling and at least one nonlinear extra
materially coupling F to the outer pentagon."""
import sys
import inner_miner
_orig=inner_miner.rand_inner_conds

def focused(rng):
    for _ in range(250):
        conds=_orig(rng)
        if conds is None:continue
        extra=conds[2:]
        hinge=False;fcoup=False
        for c in extra:
            letters=set(''.join(str(x) for x in c[1:]))
            if 'D' in letters and letters<=set('CDE') and len(letters)>=2:hinge=True
            if 'F' in letters and len(letters&set('ABCDE'))>=1:fcoup=True
        if hinge and fcoup:return conds
    return None

inner_miner.rand_inner_conds=focused
if __name__=='__main__':
    inner_miner.inner_worker(int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]) if len(sys.argv)>4 else 512)
