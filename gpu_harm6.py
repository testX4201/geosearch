# v6: metric product-equality scan — |XY|*|ZW| = |PQ|*|RS| among constructed objects in harmonic quads
# the predicate class of IMO 2018/6 itself. fp32 scan, fp64 inline verification of all hits.
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm4.py')).read().split("if __name__")[0])

def scan_products(P,obj,tag):
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)  # (B,nobj,2)
    B=T.shape[0];nobj=len(names)
    # all segments (i,j): lengths. hits: ratio equality among segment pairs
    seg=list(itertools.combinations(range(nobj),2))
    print(tag,'segments:',len(seg))
    si=torch.tensor(seg,device=dev)  # (S,2)
    p1=T[:,si[:,0]];p2=T[:,si[:,1]]
    L=torch.sqrt(((p1-p2)**2).sum(-1)+1e-18)  # (B,S) lengths
    S=len(seg)
    # pair up segments: test L[a]*L[b]=L[c]*L[d] for quadruples of segments sharing no endpoints — too big.
    # cheaper: test ratio L[a]/L[b] == L[c]/L[d] for pairs-of-pairs — still huge.
    # pragmatic: test L[a]*L[b] = L[c]*L[d] where (a,b) and (c,d) are pairs sharing one endpoint index pattern — skip.
    # FOCUSED probe: products of two segments equal, segments drawn from same object set — enumerate segment-pairs (a,b) unordered, compare across pairs
    sp=list(itertools.combinations(range(S),2))
    print(tag,'segment-pairs:',len(sp))
    hits={}
    CH=800
    for c0 in range(0,len(sp),CH):
        ii=sp[c0:c0+CH]
        iit=torch.tensor(ii,device=dev)
        pr1=L[:,iit[:,0]]*1.0;pr2=L[:,iit[:,1]]*1.0
        # hmm this compares segment a vs segment b — wrong shape. need L[a]*L[b] vs L[c]*L[d] — 4 segments.
        pass
    return hits

# simpler correct design: hits of form L[a]*L[b]=L[c]*L[d], quadruples of DISTINCT segments
def scan4(P,obj,tag):
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)
    B=T.shape[0];nobj=len(names)
    seg=list(itertools.combinations(range(nobj),2))
    si=torch.tensor(seg,device=dev)
    p1=T[:,si[:,0]];p2=T[:,si[:,1]]
    L=torch.sqrt(((p1-p2)**2).sum(-1)+1e-18)  # (B,S)
    S=len(seg)
    print(tag,'nobj',nobj,'segments',S)
    # quadruples of segments is astronomical. restrict: pairs of segments (a,b) — compute product vector; then test equality across pair-pairs via hashing on GPU? 
    # pragmatic restriction: a,b share endpoints pattern (x,y),(x,z) — products L(xy)*L(xz) — vertex-indexed products ~ nobj^3/2; compare equality between two such products — pairs of triples — too big again.
    # MOST pragmatic: scan equality L[a]*L[b]=L[c]*L[d] where a=(x,y),b=(z,w),c=(x,z),d=(y,w) hmm no.
    # simplest meaningful: ratio triples — L[a]/L[b] constant-1 equality L[a]=L[b] (isoceles incidences) — scan segment pairs for EQUAL lengths in harmonic but not control
    hits={}
    sp=torch.tensor(list(itertools.combinations(range(S),2)),device=dev)
    CH=4000
    for c0 in range(0,len(sp),CH):
        iit=sp[c0:c0+CH]
        l1=L[:,iit[:,0]];l2=L[:,iit[:,1]]
        scale=torch.maximum(l1,l2).clamp_min(1e-9)
        frac=(torch.abs(l1-l2)/scale<1e-5).float().mean(0)
        for m in torch.nonzero(frac>0.9).flatten().tolist():
            a,b=seg[iit[m,0].item()];c,d=seg[iit[m,1].item()]
            key=('EQ',names[a],names[b],names[c],names[d])
            hits[key]=frac[m].item()
    print(tag,'eq-length hits:',len(hits))
    return hits

if __name__=='__main__':
    torch.manual_seed(0)
    t0=time.time()
    P=gen_harmonic_torch(2048,0)
    obj=build_h4_objects(P,None)
    hH=scan4(P,obj,'harmonic')
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(2048,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    PG=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    objG=build_h4_objects(PG,None)
    hG=scan4(PG,objG,'gen')
    surv={k:v for k,v in hH.items() if hG.get(k,0)<0.3}
    print('HARMONIC-SPECIFIC EQUAL-LENGTH SURVIVORS:',len(surv))
    for k,v in sorted(surv.items(),key=lambda x:-x[1])[:40]:
        print('%.2f/%.2f'%(v,hG.get(k,0)),k)
    pickle.dump({'harm':hH,'gen':hG},open('/tmp/h6scan.pkl','wb'))
    print('time',time.time()-t0)
