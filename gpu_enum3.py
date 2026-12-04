"""Depth-3: second-order circles — tangent lines to circles through constructed points,
incidence/concurrence scanning. Builds on gpu_enum2 objects."""
import torch,itertools,time,sys,pickle
import numpy as np
dev='cuda'
exec(open('/tmp/gpu_enum2.py').read().split("if __name__")[0])

def tangent_at(pt,cen):
    # tangent line at pt on circle centered cen: perpendicular to radius
    d=pt-cen
    # line with normal d through pt
    a,b=d[...,0],d[...,1]
    c=-(a*pt[...,0]+b*pt[...,1])
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 4096
    torch.manual_seed(0)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P2,names,anc=build_depth2(P,L)
    N=len(names)
    print('base objects:',N,flush=True)
    anc_t=torch.tensor(anc,device=dev)
    finite=torch.isfinite(P2).all(-1)
    # structured subset indices for circle triples: vertices, midpoints, centers, X/Y/Z intersections, arc mids
    core=[]
    for i,nm in enumerate(names):
        if len(nm)==1 or nm.startswith(('mid(','ortho(','incen(','centr(','inter(','arcmid')):
            core.append(i)
    print('core objects for circles:',len(core),flush=True)
    # circle triples: all triples of core objects — vectorize chunks
    trip=list(itertools.combinations(core,3))
    print('circle triples:',len(trip),flush=True)
    results=[]
    thresh=4e-5;minshare=0.9
    chunk=256
    tidx=torch.tensor(trip,device=dev)
    # scan: tangent at first point of triple, incidence of any base object
    ptidx=torch.arange(N,device=dev)
    for s in range(0,len(trip),chunk):
        idx=tidx[s:s+chunk]  # (c,3)
        pa=P2[:,idx[:,0]];pb=P2[:,idx[:,1]];pc=P2[:,idx[:,2]]
        cen,rad=circ3(pa,pb,pc)
        valid=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]&(rad>1e-4)&(rad<50)
        for anchor in range(3):
            ppt=[pa,pb,pc][anchor]
            tang=tangent_at(ppt,cen)
            for m0 in range(0,N,64):
                m1=min(m0+64,N)
                pts=P2[:,m0:m1]
                lv=tang.unsqueeze(2)
                xv=pts.unsqueeze(1)
                dist=(lv[...,0]*xv[...,0]+lv[...,1]*xv[...,1]+lv[...,2]).abs()
                finm=torch.isfinite(pts).all(-1).unsqueeze(1)&valid.unsqueeze(-1)
                ok=(dist<thresh)&finm
                shares=ok.float().mean(0)
                hits=torch.nonzero(shares>=minshare)
                for h in hits.tolist():
                    ti,mi=h
                    globm=m0+mi
                    if globm in [int(x) for x in idx[ti]]:continue
                    u=int(anc_t[idx[ti,0]]|anc_t[idx[ti,1]]|anc_t[idx[ti,2]]|anc_t[globm])
                    if (u&15)!=15:continue
                    results.append(('tang',(int(idx[ti,anchor]),int(idx[ti,(anchor+1)%3]),int(idx[ti,(anchor+2)%3]),globm),float(shares[ti,mi]),
                        (names[int(idx[ti,anchor])],names[int(idx[ti,(anchor+1)%3])],names[int(idx[ti,(anchor+2)%3])],names[globm])))
        if s%(chunk*40)==0:print('progress',s,'hits',len(results),'time',time.time()-T0,flush=True)
    print('done in',time.time()-T0,'hits',len(results),flush=True)
    pickle.dump({'res':results,'names':names},open('/tmp/gpu_enum3_hits.pkl','wb'))
    seen=set()
    for r in sorted(results,key=lambda x:-x[2])[:120]:
        key=r[3]
        if key in seen:continue
        seen.add(key)
        print('%.2f'%r[2],r[0],'tangent@'+r[3][0]+'to circ('+r[3][0]+','+r[3][1]+','+r[3][2]+') through',r[3][3])
