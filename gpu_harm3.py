"""Harmonic scan v2: tangent objects included (IMO2018/6 objects), deeper scan, control-diff builtin."""
import torch,itertools,time,sys,pickle,random
dev='cuda'
exec(open('/tmp/gpu_enum2.py').read().split("if __name__")[0])
exec(open('/tmp/gpu_harmonic.py').read().split("if __name__")[0].split('def gen_harmonic')[1].replace('"""harmonic: sin(a/2)sin(g/2)=ratio*sin(b/2)sin(d/2). ratio=1 classical harmonic."""','',1).join(['def gen_harmonic(B,seed=0,ratio=1.0):','\n']) if False else '')
# simpler: import gen_harmonic from gpu_harmonic by exec of its function
src=open('/tmp/gpu_harmonic.py').read()
gstart=src.find('def gen_harmonic')
gend=src.find("if __name__")
exec(src[gstart:gend])

def build_harmonic_objects(P,L):
    P2,names,anc=build_depth2(P,L)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    # tangent lines at vertices (unit circle): p.x=1
    vt=[]
    for i in range(4):
        pi=P[:,i]
        vt.append(torch.stack([pi[...,0],pi[...,1],-torch.ones_like(pi[...,0])],dim=-1))
    # tangent intersections: adjacent vertices tangents + diagonal tangents pairs
    for i,j,nm in [(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(3,0,'DA'),(0,2,'AC'),(1,3,'BD')]:
        add(inter_ll(vt[i],vt[j]),'tg'+nm,(1<<i)|(1<<j))
    # intersections of tangent lines with opposite sides/diagonals (depth2.5): tg-vertex tangent line ∩ base lines
    ln=['AB','BC','CD','DA','AC','BD']
    for vi in range(4):
        for li in range(6):
            add(inter_ll(vt[vi],L[:,li]),f'tgx{chr(65+vi)}.{ln[li]}',(1<<vi)|anc[0]&0)
    P3=torch.stack(objs,dim=1)
    return P3,names,anc

def scan_objects(P2,names,anc,B,nsamp=9000):
    N=len(names)
    res=[]
    fin=torch.isfinite(P2).all(-1)
    big=(P2*P2).sum(-1).sqrt()<40
    ok0=fin&big
    anc_t=torch.tensor(anc,device=dev)
    random.seed(0)
    thresh=4e-5;minshare=0.92
    idxs=[]
    seen=set()
    while len(idxs)<nsamp:
        t=tuple(sorted(random.sample(range(N),3)))
        if t not in seen:seen.add(t);idxs.append(t)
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
            res.append((tuple(sorted((names[i],names[j],names[k]))),float(sh[h])))
    # concyc
    qidxs=[];seen=set()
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
            res.append((('CC',)+tuple(sorted(tuple(names[x]for x in qq))),float(sh[h])))
    return res

if __name__=='__main__':
    T0=time.time()
    B=8192
    PH=gen_harmonic(B,seed=0)
    torch.manual_seed(1)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    PG=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    out={}
    for tag,P in [('harm',PH),('gen',PG)]:
        L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
        P3,names,anc=build_harmonic_objects(P,L)
        res=scan_objects(P3,names,anc,B)
        out[tag]={}
        for sig,sh in res:
            out[tag][sig]=max(out[tag].get(sig,0),sh)
        print(tag,'objects',len(names),'hits',len(out[tag]),'time',time.time()-T0,flush=True)
    hs=out['harm'];gs=out['gen']
    only=[(k,v) for k,v in hs.items() if k not in gs]
    print('harmonic-only:',len(only))
    pickle.dump({'only':only,'hs':hs,'gs':gs},open('/tmp/harm3.pkl','wb'))
    for k,v in sorted(only,key=lambda x:-x[1])[:40]:
        print('%.2f %s'%(v,k))
