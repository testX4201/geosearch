# v9: ANGLE-EQUALITY scan — angle((V,P1),(V,P2)) == angle((V,P3),(V,P4)) at object vertices
# richest olympiad predicate class, never scanned. vertex-generated objects: arcmid cevians, bisector intersections
import torch,time,itertools,os,pickle
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def scan_ang(P,obj,tag):
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)  # (B,nobj,2)
    B=T.shape[0];nobj=len(names)
    print(tag,'objects',nobj)
    # vertex objects: restrict to vertices ABCD + X,Y,Z (sensible angle vertices); endpoints: all objects
    vnames=['A','B','C','D','X','Y','Z']
    vidx=[names.index(v) for v in vnames]
    ep=list(range(nobj))
    hits={}
    for vi,vn in zip(vidx,vnames):
        V=T[:,vi]  # (B,2)
        dirs=T-V.unsqueeze(1)  # (B,nobj,2) direction vectors from V
        # angles between pairs — use normalized complex ratio: cosine of angle between pairs
        ln=torch.sqrt((dirs*dirs).sum(-1)+1e-18)
        nd=dirs/ln.unsqueeze(-1)
        # pairs of endpoints: (i,j) representing ray i,j — test angle(i,j)==angle(k,l) with i<j,k<l, disjoint
        pairs=list(itertools.combinations(ep,2))
        # exclude pairs including vi itself
        pairs=[p for p in pairs if vi not in p]
        pi=torch.tensor(pairs,device=dev)
        d1=nd[:,pi[:,0]];d2=nd[:,pi[:,1]]
        cosang=(d1*d2).sum(-1).clamp(-1,1)  # (B,npairs)
        sinang=(d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0])
        # angle equality test: compare angle pairs — cos equal AND sign pattern — use cos^2 hmm oriented
        # pragmatic: test cos equality across pair-pairs
        pp=list(itertools.combinations(range(len(pairs)),2))
        # filter: disjoint endpoints
        ppf=[]
        for a,b in pp:
            s1=set(pairs[a]);s2=set(pairs[b])
            if not s1&s2:ppf.append((a,b))
        print(tag,vn,'pairpairs:',len(ppf))
        CH=2000
        for c0 in range(0,len(ppf),CH):
            chunk=ppf[c0:c0+CH]
            ci=torch.tensor(chunk,device=dev)
            c1=cosang[:,ci[:,0]];c2=cosang[:,ci[:,1]]
            s1=sinang[:,ci[:,0]];s2=sinang[:,ci[:,1]]
            # equal angles: cos match AND sin magnitude match (allow supplementary? strict: both match)
            match=((torch.abs(c1-c2)<2e-5)&(torch.abs(s1.abs()-s2.abs())<2e-5)).float().mean(0)
            for m in torch.nonzero(match>0.92).flatten().tolist():
                a,b=chunk[m]
                key=('ANGeq',vn,pairs[a],pairs[b])
                hits[key]=match[m].item()
    print(tag,'angle hits:',len(hits))
    return hits

if __name__=='__main__':
    torch.manual_seed(0)
    t0=time.time()
    P=gen_harmonic_torch(2048,0)
    obj=build_h4_objects(P,None)
    hH=scan_ang(P,obj,'harmonic')
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(2048,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    PG=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    objG=build_h4_objects(PG,None)
    hG=scan_ang(PG,objG,'gen')
    surv={k:v for k,v in hH.items() if hG.get(k,0)<0.25}
    print('HARMONIC-SPECIFIC ANGLE SURVIVORS:',len(surv))
    out=[]
    for k,v in sorted(surv.items(),key=lambda x:-x[1]):
        nm=list(obj.keys())
        pa=tuple(nm[t] for t in k[2]);pb=tuple(nm[t] for t in k[3])
        line='%.2f/%.2f angle-at-%s: (%s,%s)==(%s,%s)'%(v,hG.get(k,0),k[1],pa[0],pa[1],pb[0],pb[1])
        out.append(line)
        if len(out)<=45:print(line)
    pickle.dump({'harm':hH,'gen':hG,'lines':out},open('/tmp/h9scan.pkl','wb'))
    print('time',time.time()-t0)
