# CONDITIONAL-POINT SCAN: the IMO 2018/6 object class.
# X defined by angle(X,A,B) = angle(X,C,D) — parametrized by alpha: X = intersection of rays.
# scan relations between X and the harmonic quad structure: incidences, angle equalities, ratio relations
import torch,time,itertools,os,pickle
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def rot(v,ang):
    c=torch.cos(ang);s=torch.sin(ang)
    x=v[...,0]*c-v[...,1]*s;y=v[...,0]*s+v[...,1]*c
    return torch.stack([x,y],-1)

def scan_cond(nalph=24,tag='harmonic',seed=0,n=1024):
    torch.manual_seed(seed)
    if tag=='harmonic':
        P=gen_harmonic_torch(n,seed)
    else:
        g=torch.Generator(device=dev).manual_seed(seed+99)
        ts=torch.rand(n,4,device=dev,generator=g)*5.5
        ts,_=torch.sort(ts,1)
        P=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    obj=build_h4_objects(P,None)
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)  # (B,nobj,2)
    B=T.shape[0]
    A,Bv,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    hits={}
    for ai in range(nalph):
        alpha=torch.tensor(0.15+ai*0.25,device=dev)
        # ray from A: direction rot(B-A, alpha); ray from C: direction rot(D-C, alpha)
        r1=rot(Bv-A,alpha)
        r2=rot(D-C,alpha)
        # intersect lines A+t r1, C+s r2
        det=r1[:,0]*(-r2[:,1])-(-r2[:,0])*r1[:,1]
        det=torch.where(torch.abs(det)<1e-9,torch.sign(det)*1e-9+1e-9,det)
        rhs=C-A
        t=(rhs[:,0]*(-r2[:,1])-(-r2[:,0])*rhs[:,1])/det
        X=A+t.unsqueeze(-1)*r1
        # SCAN predicates involving X vs object system:
        # 1. collinearity X with pairs of objects
        nobj=len(names)
        pairs=list(itertools.combinations(range(nobj),2))
        pi=torch.tensor(pairs,device=dev)
        q1=T[:,pi[:,0]];q2=T[:,pi[:,1]]
        xx=X[:,None,0];xy=X[:,None,1]
        cr=(q2[...,0]-q1[...,0])*(xy-q1[...,1])-(q2[...,1]-q1[...,1])*(xx-q1[...,0])
        scale=(torch.abs(q2[...,0]-q1[...,0])+torch.abs(xy-q1[...,1])+torch.abs(q2[...,1]-q1[...,1])+torch.abs(xx-q1[...,0])).clamp_min(1e-9)
        frac=(torch.abs(cr)/scale<1e-6).float().mean(0)
        for m in torch.nonzero(frac>0.85).flatten().tolist():
            key=('Xcoll',round(alpha.item(),2),names[pairs[m][0]],names[pairs[m][1]])
            hits[key]=max(hits.get(key,0),frac[m].item())
        # 2. X on circle through triples? expensive — skip for now
        # 3. angle relations at X: angle((X,A),(X,B)) vs angle((X,C),(X,D)) sums
        # compute for all alpha: measure angle BXA + DXC proximity to pi
    # aggregate: hits holding across MANY alphas are theorems (alpha-independent incidence)
    return hits,names

if __name__=='__main__':
    t0=time.time()
    hH,nm=scan_cond(24,'harmonic',0)
    hG,_=scan_cond(24,'gen',1)
    # alpha-independent survivors: key without alpha must appear for many alphas in harm, few in gen
    from collections import Counter
    chH=Counter((k[2],k[3]) for k in hH)
    chG=Counter((k[2],k[3]) for k in hG)
    print('HARM cond hits total',len(hH),'GEN',len(hG))
    print('alpha-robust harmonic X-collinearities (>=12 alphas, gen<=2):')
    cnt=0
    for k in sorted(chH,key=lambda x:-chH[x]):
        if chH[k]>=12 and chG.get(k,0)<=2:
            print('alphas:',chH[k],'gen:',chG.get(k,0),k)
            cnt+=1
            if cnt>40:break
    pickle.dump({'hH':hH,'hG':hG,'chH':chH,'chG':chG},open('/tmp/condscan.pkl','wb'))
    print('time',time.time()-t0)
