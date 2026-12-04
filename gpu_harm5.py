# v5: perpendicularity/parallelism scan in harmonic quads — angle-type predicates, different noise structure
import torch,time,itertools,os,pickle
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm4.py')).read().split("if __name__")[0])

def scan_perp(P,names_obj,tag):
    obj=names_obj
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)
    B=T.shape[0];nobj=len(names)
    pairs=list(itertools.combinations(range(nobj),2))
    # connectors = lines through pairs; test perp/parallel between connector pairs sharing no endpoints
    hits={}
    idx4=list(itertools.combinations(range(nobj),4))
    print(tag,'quadruples:',len(idx4))
    CH=1500
    for c0 in range(0,len(idx4),CH):
        ii=idx4[c0:c0+CH]
        iit=torch.tensor(ii,device=dev)
        p=T[:,iit.reshape(-1)].reshape(B,len(ii),4,2)
        d1=p[:,:,1]-p[:,:,0]  # line 1 direction
        d2=p[:,:,3]-p[:,:,2]
        len1=(d1*d1).sum(-1).clamp_min(1e-12);len2=(d2*d2).sum(-1).clamp_min(1e-12)
        cosang=(d1*d2).sum(-1)/(len1.sqrt()*len2.sqrt())
        cosang2=(d1*d2).sum(-1)**2/(len1*len2)
        perpfrac=(torch.abs(cosang)<2e-5).float().mean(0)
        parafrac=(torch.abs(1-cosang2)<1e-6).float().mean(0)
        for m in torch.nonzero(perpfrac>0.9).flatten().tolist():
            key=('PERP',)+tuple(names[t] for t in ii[m])
            hits[key]=perpfrac[m].item()
        for m in torch.nonzero(parafrac>0.9).flatten().tolist():
            key=('PARA',)+tuple(names[t] for t in ii[m])
            hits[key]=parafrac[m].item()
    print(tag,'hits:',len(hits))
    return hits

if __name__=='__main__':
    torch.manual_seed(0)
    t0=time.time()
    P=gen_harmonic_torch(2048,0)
    obj=build_h4_objects(P,None)
    hH=scan_perp(P,obj,'harmonic')
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(2048,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    PG=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    objG=build_h4_objects(PG,None)
    hG=scan_perp(PG,objG,'gen')
    surv={k:v for k,v in hH.items() if hG.get(k,0)<0.3}
    print('HARMONIC-SPECIFIC PERP/PARA SURVIVORS:',len(surv))
    for k,v in sorted(surv.items(),key=lambda x:-x[1])[:40]:
        print('%.2f/%.2f'%(v,hG.get(k,0)),k)
    pickle.dump({'harm':hH,'gen':hG},open('/tmp/h5scan.pkl','wb'))
    print('time',time.time()-t0)
