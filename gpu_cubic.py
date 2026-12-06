# cocubicity scan: 10 points on one cubic — det of 10x10 [x³,x²y,xy²,y³,x²,xy,y²,x,y,1]
# combos: A,B,C,D fixed + 6 of 18 other objects (non-cyclic quad object space)
import torch,numpy as np,time
dev='cuda'
torch.set_default_dtype(torch.float64)
from gpu_hyp2 import objects_ncq2
def scan_cubic(nbatch=1024,nb=60,seed0=0):
    from itertools import combinations
    torch.manual_seed(seed0)
    t0=time.time()
    hits={}
    for b in range(nb):
        pts=torch.rand(nbatch,4,2,device=dev)*2-1
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        O=objects_ncq2(A,B,C,D)
        names=sorted(O.keys())
        vidx=[names.index(x) for x in ['A','B','C','D']]
        rest=[i for i in range(len(names)) if names[i] not in ('A','B','C','D')]
        P=torch.stack([O[k] for k in names],1)
        combos0=list(combinations(rest,6))
        COLL=[{'A','B','E'},{'C','D','E'},{'A','D','F'},{'B','C','F'},{'A','C','G'},{'B','D','G'},
              {'A','B','mAB'},{'C','D','mCD'},{'A','C','mAC'},{'B','D','mBD'},{'A','D','mAD'},{'B','C','mBC'},
              {'E','F','mEF'},{'E','G','mEG'},{'F','G','mFG'}]
        def okcomb(comb):
            ns={'A','B','C','D'}|{names[i] for i in comb}
            for cl in COLL:
                if len(ns&cl)>=3: return False
            return True
        combos=[c for c in combos0 if okcomb(c)]
        nc=len(combos)
        best=torch.zeros(nc,device=dev)
        cntz=torch.zeros(nc,device=dev)
        for c0 in range(0,nc,16):
            ch=combos[c0:c0+16]
            rows=[]
            for comb in ch:
                idx=list(vidx)+list(comb)
                rows.append(P[:,idx,:])
            sel=torch.stack(rows,1)  # (n,16,10,2)
            x=sel[...,0];y=sel[...,1]
            Mm=torch.stack([x**3,x*x*y,x*y*y,y**3,x*x,x*y,y*y,x,y,torch.ones_like(x)],-1)
            rn=torch.norm(Mm,dim=-1,keepdim=True).clamp(min=1e-12)
            Mn=Mm/rn
            sv=torch.linalg.svdvals(Mn)  # (n,16,10) descending
            s9=sv[...,-2];s10=sv[...,-1]
            # genuine hit: s10 tiny AND s9 not tiny (rank exactly 9, unique cubic)
            z=((s10<1e-9)&(s9>1e-4)).float()
            cntz[c0:c0+16]+=z.sum(0)
            del sel,Mm,Mn,sv
        for ci in range(nc):
            if cntz[ci]>nbatch*0.9:
                hits[tuple(names[i] for i in list(vidx)+list(combos[ci]))]=hits.get(tuple(names[i] for i in list(vidx)+list(combos[ci])),0)+1
        if b%10==0:
            print('b',b,'nc',nc,'rate',nbatch/(time.time()-t0+1e-9),'hits',len(hits),flush=True)
    print('CUBICDONE')
    for k,v in sorted(hits.items(),key=lambda kv:-kv[1])[:20]:
        print('hit',v,k)
if __name__=='__main__':
    scan_cubic()
