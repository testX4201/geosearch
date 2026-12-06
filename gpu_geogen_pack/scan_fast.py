"""Vectorized aligned scan: chunk tuple-dimension into tensors."""
import torch,itertools,time,sys,pickle
import numpy as np
dev='cuda'

def circ3(p,q,r):
    d=2*(p[...,0]*(q[...,1]-r[...,1])+q[...,0]*(r[...,1]-p[...,1])+r[...,0]*(p[...,1]-q[...,1]))
    d=torch.where(d.abs()<1e-9,torch.full_like(d,1e-9),d)
    p2=(p*p).sum(-1);q2=(q*q).sum(-1);r2=(r*r).sum(-1)
    ux=(p2*(q[...,1]-r[...,1])+q2*(r[...,1]-p[...,1])+r2*(p[...,1]-q[...,1]))/d
    uy=(p2*(r[...,0]-q[...,0])+q2*(p[...,0]-r[...,0])+r2*(q[...,0]-p[...,0]))/d
    c=torch.stack([ux,uy],dim=-1)
    return c,((c-p)**2).sum(-1).sqrt()

T0=time.time()

def scan_fast(P1,names,anc,thresh=4e-5,minshare=0.9,chunk=512):
    B,N,_=P1.shape
    finite=torch.isfinite(P1).all(-1)
    anc_t=torch.tensor(anc,device=dev)
    results=[]
    trip=[t for t in itertools.combinations(range(N),3) if not (t[0]<4 and t[1]<4 and t[2]<4)]
    print('triples:',len(trip),flush=True)
    tidx=torch.tensor(trip,device=dev)
    for s in range(0,len(trip),chunk):
        idx=tidx[s:s+chunk]
        a=P1[:,idx[:,0]];b=P1[:,idx[:,1]];c=P1[:,idx[:,2]]
        v1=b-a;v2=c-a
        cr=(v1[...,0]*v2[...,1]-v1[...,1]*v2[...,0]).abs()
        nv=((v1*v1).sum(-1).sqrt()*(v2*v2).sum(-1).sqrt()).clamp_min(1e-9)
        sc=cr/nv
        dist=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),((a-c)**2).sum(-1))
        fin=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]
        ok=(sc<thresh)&fin&(dist>1e-4)&(nv>1e-3)
        shares=ok.float().mean(0)
        ai=anc_t[idx[:,0]];aj=anc_t[idx[:,1]];ak=anc_t[idx[:,2]]
        u=(ai|aj|ak).cpu().numpy()
        for t_i in torch.nonzero(shares>=minshare).flatten().tolist():
            if (int(u[t_i])&15)==15:
                results.append(('coll',tuple(int(x) for x in idx[t_i]),float(shares[t_i]),(names[int(idx[t_i,0])],names[int(idx[t_i,1])],names[int(idx[t_i,2])])))
    print('coll hits:',len(results),'time',time.time()-T0,flush=True)
    quad=[t for t in itertools.combinations(range(N),4) if sum(1 for x in t if x>=4)>=2]
    print('quadruples:',len(quad),flush=True)
    qidx=torch.tensor(quad,device=dev)
    for s in range(0,len(quad),chunk//2):
        idx=qidx[s:s+chunk//2]
        a=P1[:,idx[:,0]];b=P1[:,idx[:,1]];c=P1[:,idx[:,2]];d=P1[:,idx[:,3]]
        cen,rad=circ3(a,b,c)
        err=(((d-cen)**2).sum(-1).sqrt()-rad).abs()/rad.clamp_min(1e-6)
        fin=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]&finite[:,idx[:,3]]
        d2s=[((x-y)**2).sum(-1) for x,y in [(a,b),(a,c),(a,d),(b,c),(b,d),(c,d)]]
        dist=torch.minimum(torch.minimum(torch.minimum(d2s[0],d2s[1]),torch.minimum(d2s[2],d2s[3])),torch.minimum(d2s[4],d2s[5]))
        ok=(err<thresh)&fin&(dist>1e-4)&(rad<50)&(rad>1e-4)
        shares=ok.float().mean(0)
        ai=anc_t[idx[:,0]];aj=anc_t[idx[:,1]];ak=anc_t[idx[:,2]];am=anc_t[idx[:,3]]
        u=(ai|aj|ak|am).cpu().numpy()
        for t_i in torch.nonzero(shares>=minshare).flatten().tolist():
            if (int(u[t_i])&15)==15:
                results.append(('conc',tuple(int(x) for x in idx[t_i]),float(shares[t_i]),(names[int(idx[t_i,0])],names[int(idx[t_i,1])],names[int(idx[t_i,2])],names[int(idx[t_i,3])])))
        if s%(chunk*80)==0:print('quad progress',s,'time',time.time()-T0,flush=True)
    return results

if __name__=='__main__':
    exec(open('/home/ubuntu/repos/geosearch/gpu_geogen_pack/gpu_enum.py').read().split('if __name__')[0])
    B=int(sys.argv[1]) if len(sys.argv)>1 else 2048
    torch.manual_seed(0)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P1,names,anc=build_depth1(P,L)
    print('objects:',len(names),flush=True)
    res=scan_fast(P1,names,anc)
    print('done in',time.time()-T0,'hits',len(res),flush=True)
    pickle.dump({'res':res,'names':names},open('/tmp/gpu_enum_hits.pkl','wb'))
    for r in sorted(res,key=lambda x:-x[2])[:80]:
        print('%.2f'%r[2],r[0],' | '.join(r[3]))
