# v8: CONCYCLICITY scan in harmonic quads with arcmid-enriched objects, on-circle artifact filtering
import torch,time,itertools,os,pickle
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def scan_cc(P,obj,tag):
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)
    B=T.shape[0];nobj=len(names)
    idx4=list(itertools.combinations(range(nobj),4))
    print(tag,'concyc quadruples:',len(idx4))
    hits={}
    CH=600
    for c0 in range(0,len(idx4),CH):
        ii=torch.tensor(idx4[c0:c0+CH],device=dev)
        p=T[:,ii.reshape(-1)].reshape(B,len(ii),4,2)
        # concyc test: oriented-determinant — use circle determinant in exactly fp32, then normalized
        x=p[...,0];y=p[...,1]
        x2=x*x+y*y
        # determinant of 4x4 [x2,x,y,1] rows — compute via cofactor on last column trick
        def det3(M):  # (B,n,3,3)
            return (M[...,0,0]*(M[...,1,1]*M[...,2,2]-M[...,1,2]*M[...,2,1])
                   -M[...,0,1]*(M[...,1,0]*M[...,2,2]-M[...,1,2]*M[...,2,0])
                   +M[...,0,2]*(M[...,1,0]*M[...,2,1]-M[...,1,1]*M[...,2,0]))
        # subtract point0 for numerical stability: circle test via oriented area of differences
        q=p-p[:,:,0:1,:]
        xx=q[...,0];yy=q[...,1]
        xx2=xx*xx+yy*yy
        M=torch.stack([xx2,xx,yy],-1)  # (B,n,4,3)
        # compute det of 4x3 rows hmm — need 4x4. standard: points concyclic iff det[[x2,y2... ]] hmm
        # use: concat ones column
        ones=torch.ones_like(xx2).unsqueeze(-1)
        M4=torch.cat([xx2.unsqueeze(-1),xx.unsqueeze(-1),yy.unsqueeze(-1),ones],-1)  # (B,n,4,4)
        # batched det via 4x4 formula — use torch.linalg.det in fp32 chunked
        d=torch.linalg.det(M4.float())
        scale=(xx2.abs().max(-1).values).clamp_min(1e-9)
        frac=(d.abs()/scale**2<1e-6).float().mean(0)
        for m in torch.nonzero(frac>0.9).flatten().tolist():
            key=('CC',)+tuple(names[t] for t in idx4[c0+m])
            hits[key]=frac[m].item()
    print(tag,'cc hits:',len(hits))
    return hits

if __name__=='__main__':
    torch.manual_seed(0)
    t0=time.time()
    P=gen_harmonic_torch(2048,0)
    obj=build_h4_objects(P,None)
    print('objects:',len(obj))
    hH=scan_cc(P,obj,'harmonic')
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(2048,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    PG=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    objG=build_h4_objects(PG,None)
    hG=scan_cc(PG,objG,'gen')
    # filter: exclude quadruples entirely on main circle (vertices, arcmids, sec-objects)
    def oncirc(o):
        if o in 'ABCD' or o=='O':return o in 'ABCD'
        if o.startswith('am'):return True
        if o.startswith('sec'):return True
        return False
    surv={}
    for k,v in hH.items():
        if v<0.9 or hG.get(k,0)>=0.3:continue
        objs=k[1:]
        if all(oncirc(o) for o in objs):continue
        surv[k]=v
    print('HARMONIC CONCYC SURVIVORS:',len(surv))
    for k,v in sorted(surv.items(),key=lambda x:-x[1])[:40]:
        print('%.2f/%.2f'%(v,hG.get(k,0)),k)
    pickle.dump({'harm':hH,'gen':hG},open('/tmp/h8scan.pkl','wb'))
    print('time',time.time()-t0)
