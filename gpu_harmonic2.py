"""Harmonic quadrilateral scan: cyclic + AB·CD=BC·DA, closed-form arc parametrization."""
import torch,itertools,time,sys,pickle
dev='cuda'
import os as _os
_cd=_os.path.dirname(_os.path.abspath(__file__))
exec(open(_os.path.join(_cd,'gpu_enum2.py')).read().split("if __name__")[0])

def gen_harmonic(B,seed=0,ratio=1.0):
    """harmonic: sin(a/2)sin(g/2)=ratio*sin(b/2)sin(d/2). ratio=1 classical harmonic."""
    torch.manual_seed(seed)
    # pick alpha,beta free in reasonable range; S=2pi-alpha-beta must be positive
    al=(torch.rand(B,device=dev)*0.9+0.4)*1.2  # arc gaps ~ 0.5-1.7 rad
    be=(torch.rand(B,device=dev)*0.9+0.4)*1.2
    S=2*torch.pi-al-be
    # require S>0.6 for room
    ok=S>0.6
    al=torch.where(ok,al,torch.full_like(al,1.0))
    be=torch.where(ok,be,torch.full_like(be,1.0))
    S=2*torch.pi-al-be
    # tan g = ratio*sin(b/2)*sin(S/2) / (sin(a/2) + ratio*sin(b/2)*cos(S/2))
    num=ratio*torch.sin(be/2)*torch.sin(S/2)
    den=torch.sin(al/2)+ratio*torch.sin(be/2)*torch.cos(S/2)
    g=torch.atan2(num,den)
    g=torch.where(g<0,g+torch.pi,g)  # ensure positive branch
    g=torch.minimum(torch.maximum(g,torch.full_like(g,1e-3)),S/2-1e-3)
    ga=2*g;de=S-2*g
    # arcs cumulative: A at angle 0, then gaps al,be,ga,de
    tA=torch.zeros_like(al)
    tB=tA+al;tC=tB+be;tD=tC+ga
    ang=torch.stack([tA,tB,tC,tD],dim=1)
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    return P

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 8192
    if len(sys.argv)>2 and sys.argv[2]=='generic':
        torch.manual_seed(0)
        ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
        P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    else:
        P=gen_harmonic(B)
    # sanity: harmonic condition check
    def dist(x,y):return ((x-y)**2).sum(-1).sqrt()
    AB=dist(P[:,0],P[:,1]);BC=dist(P[:,1],P[:,2]);CD=dist(P[:,2],P[:,3]);DA=dist(P[:,3],P[:,0])
    err=(AB*CD-BC*DA).abs().max()
    print('harmonic condition worst err:',float(err),flush=True)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P2,names,anc=build_depth2(P,L)
    N=len(names)
    print('objects',N,flush=True)
    # scan coll + concyc using gpu_enum2 scan_fast machinery inline: reuse scan with share
    res=[]
    fin=torch.isfinite(P2).all(-1)
    big=(P2*P2).sum(-1).sqrt()<40
    ok0=fin&big
    anc_t=torch.tensor(anc,device=dev)
    import random
    random.seed(0)
    thresh=4e-5;minshare=0.92
    idxs=list(itertools.combinations(range(N),3))
    random.shuffle(idxs);idxs=idxs[:9000]
    tidx=torch.tensor(idxs,device=dev)
    for s in range(0,len(idxs),1024):
        ti=tidx[s:s+1024]
        aa=P2[:,ti[:,0]];bb=P2[:,ti[:,1]];cc=P2[:,ti[:,2]]
        area=(bb[...,0]-aa[...,0])*(cc[...,1]-aa[...,1])-(bb[...,1]-aa[...,1])*(cc[...,0]-aa[...,0])
        scale=(((bb-aa)**2).sum(-1).sqrt()*((cc-aa)**2).sum(-1).sqrt()).clamp_min(1e-9)
        v=(area.abs()/scale<thresh)
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]
        d1=((aa-bb)**2).sum(-1)>1e-6;d2=((aa-cc)**2).sum(-1)>1e-6;d3=((bb-cc)**2).sum(-1)>1e-6
        sh=(v&ok&d1&d2&d3).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            i,j,k=[int(x)for x in ti[h]]
            u=int(anc_t[i]|anc_t[j]|anc_t[k])
            if (u&15)!=15:continue
            res.append(('coll',float(sh[h]),(names[i],names[j],names[k])))
    # concyclic quads sampled
    qidxs=[]
    seen=set()
    while len(qidxs)<5000:
        t=tuple(sorted(random.sample(range(N),4)))
        if t not in seen:seen.add(t);qidxs.append(t)
    qidx=torch.tensor(qidxs,device=dev)
    for s in range(0,len(qidxs),256):
        ti=qidx[s:s+256]
        aa=P2[:,ti[:,0]];bb=P2[:,ti[:,1]];cc=P2[:,ti[:,2]];dd=P2[:,ti[:,3]]
        cen,rad=circ3(aa,bb,cc)
        dist_=(((dd-cen)**2).sum(-1).sqrt()-rad).abs()
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]&ok0[:,ti[:,3]]&torch.isfinite(rad)&(rad<60)
        ds=[((x-y)**2).sum(-1)>1e-6 for x,y in[(aa,bb),(aa,cc),(aa,dd),(bb,cc),(bb,dd),(cc,dd)]]
        okk=ok&ds[0]&ds[1]&ds[2]&ds[3]&ds[4]&ds[5]
        sh=((dist_<thresh)&okk).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            qq=[int(x)for x in ti[h]]
            u=0
            for x in qq:u|=int(anc_t[x])
            if (u&15)!=15:continue
            res.append(('concyc',float(sh[h]),tuple(names[x]for x in qq)))
    print('scan done hits',len(res),'time',time.time()-T0,flush=True)
    pickle.dump({'res':res,'names':names},open('/tmp/gpu_harmonic_hits'+sys.argv[2]+'.pkl','wb')) if len(sys.argv)>2 else pickle.dump({'res':res,'names':names},open('/tmp/gpu_harmonic_hits.pkl','wb'))
    seen2=set()
    for r in sorted(res,key=lambda x:-x[1])[:60]:
        if r[2] in seen2:continue
        seen2.add(r[2])
        print('%.2f %s %s'%(r[1],r[0],r[2]))
