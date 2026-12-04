"""Angle-equality / perpendicularity / parallelism scanning in orthodiagonal quads.
Different noise structure: angles don't degenerate by coincidence."""
import torch,itertools,time,sys,pickle
dev='cuda'
exec(open('/tmp/gpu_ortho.py').read().split("if __name__")[0])

def build_lineset(P,L,P2,names):
    """all lines through pairs of objects (depth-1 objs + vertices) — sampled"""
    return None

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 8192
    torch.manual_seed(0)
    a=torch.rand(B,device=dev)*2+0.3
    c=torch.rand(B,device=dev)*2+0.3
    bb=torch.rand(B,device=dev)*2+0.3
    d=torch.rand(B,device=dev)*2+0.3
    P=torch.zeros(B,4,2,device=dev)
    P[:,0,0]=a;P[:,2,0]=-c;P[:,1,1]=bb;P[:,3,1]=-d
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P2,names,anc=build_objects(P,L)
    N=len(names)
    print('objects',N,flush=True)
    # lines: all connectors between object pairs, sampled; tag each with its object pair
    import random
    random.seed(0)
    prs=list(itertools.combinations(range(N),2))
    random.shuffle(prs)
    prs=prs[:400]
    print('connector lines',len(prs),flush=True)
    # build tensor (B,nl,2) direction vectors — angle via direction
    la=[];lb=[]
    for i,j in prs:
        dvec=P2[:,j]-P2[:,i]
        la.append(dvec)
    D=torch.stack(la,dim=1)  # (B,nl,2)
    # normalize
    nrm=(D*D).sum(-1).sqrt().clamp_min(1e-9).unsqueeze(-1)
    Dn=D/nrm
    # pairwise angle equality: cos sim either ±1 (parallel) — for angle-equality mod 180 use abs cos =1 trivially parallel only. Instead: compare angles BETWEEN pairs of lines: angle(l1,l2)=angle(l3,l4) — expensive. start with parallel/perp scan over connector lines:
    res=[]
    nl=len(prs)
    lpair=list(itertools.combinations(range(nl),2))
    random.shuffle(lpair)
    lpair=lpair[:60000]
    fin=torch.isfinite(Dn).all(-1)
    for s in range(0,len(lpair),4096):
        batch=lpair[s:s+4096]
        ti=torch.tensor(batch,device=dev)
        x=Dn[:,ti[:,0]];y=Dn[:,ti[:,1]]
        cross=(x[...,0]*y[...,1]-x[...,1]*y[...,0]).abs()
        dot=(x[...,0]*y[...,0]+x[...,1]*y[...,1]).abs()
        ok=fin[:,ti[:,0]]&fin[:,ti[:,1]]
        # distinctness: pairs must not share objects (construction trivial)
        shp=((cross<2e-5)&ok).float().mean(0)
        sho=((dot<2e-5)&ok).float().mean(0)
        for h in torch.nonzero(shp>=0.97).flatten().tolist():
            i,j=batch[h]
            pi,pj=prs[i];qj,rj=prs[j]
            if len({pi,pj,qj,rj})<4:continue
            res.append(('para',float(shp[h]),((names[pi],names[pj]),(names[qj],names[rj]))))
        for h in torch.nonzero(sho>=0.97).flatten().tolist():
            i,j=batch[h]
            pi,pj=prs[i];qj,rj=prs[j]
            if len({pi,pj,qj,rj})<4:continue
            res.append(('perp',float(sho[h]),((names[pi],names[pj]),(names[qj],names[rj]))))
    print('hits',len(res),'time',time.time()-T0,flush=True)
    pickle.dump({'res':res},open('/tmp/gpu_angle_hits.pkl','wb'))
    seen=set()
    for r in sorted(res,key=lambda x:-x[1])[:60]:
        key=(r[0],tuple(sorted([tuple(sorted(r[2][0])),tuple(sorted(r[2][1]))])))
        if key in seen:continue
        seen.add(key)
        print('%.2f %s %s || %s'%(r[1],r[0],r[2][0],r[2][1]))
