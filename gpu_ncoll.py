import torch,numpy as np,time
exec(open('gpu_hyp.py').read().split('def scan_hyp')[0].split('import torch')[1].replace('torch,numpy as np,time,sys,os','',1) if False else '')
dev='cuda'
from gpu_hyp import lineX_t,circum_t,orthoc,objects_ncq
def scan_coll(nbatch=2048,nb=60,seed0=0):
    from itertools import combinations
    torch.manual_seed(seed0)
    t0=time.time()
    hits={}
    for b in range(nb):
        pts=torch.rand(nbatch,4,2,device=dev)*2-1
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        O=objects_ncq(A,B,C,D)
        names=sorted(O.keys())
        P=torch.stack([O[k] for k in names],1)
        K=len(names)
        combos=list(combinations(range(K),3))
        nc=len(combos)
        arr=torch.zeros(nbatch,nc,device=dev)
        for c0 in range(0,nc,128):
            ch=combos[c0:c0+128]
            cidx=torch.tensor(ch,device=dev)
            sel=P[:,cidx,:]  # (n,nc2,3,2)
            p1=sel[:,:,0];p2=sel[:,:,1];p3=sel[:,:,2]
            d=p2-p1;e=p3-p1
            cr=(d[...,0]*e[...,1]-d[...,1]*e[...,0]).abs()
            arr[:,c0:c0+128]=cr/(torch.norm(d,dim=-1)*torch.norm(e,dim=-1)).clamp(min=1e-12)
        ex=(arr<1e-8).float().mean(0)
        for ci in range(nc):
            hits[ci]=hits.get(ci,0.0)+ex[ci].item()
        if b%10==0: print('b',b,'rate',nbatch/(time.time()-t0+1e-9),flush=True)
    print('COLLDONE')
    for ci,sc in sorted(hits.items(),key=lambda kv:-kv[1])[:40]:
        print(f'frac {sc/nb:.2f}', tuple(names[i] for i in combos[ci]))
if __name__=='__main__':
    scan_coll()
