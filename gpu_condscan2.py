# conditional-point scan v2: ANGLE relations at X (the IMO 2018/6 predicate class)
# validation target: angle BXA + DXC = pi MUST appear in harmonic but not gen — proves methodology
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def rot(v,ang):
    c=torch.cos(ang);s=torch.sin(ang)
    x=v[...,0]*c-v[...,1]*s;y=v[...,0]*s+v[...,1]*c
    return torch.stack([x,y],-1)

def angat(P1,V,P2):
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    cosang=((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1)
    return torch.acos(cosang)

def scan_anglesum(tag,seed,n,nalph):
    torch.manual_seed(seed)
    if tag=='harmonic':P=gen_harmonic_torch(n,seed)
    else:
        g=torch.Generator(device=dev).manual_seed(seed+99)
        ts=torch.rand(n,4,device=dev,generator=g)*5.5
        ts,_=torch.sort(ts,1)
        P=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    verts={'A':A,'B':B,'C':C,'D':D}
    # measure: for vertex pairs (V1,V2),(V3,V4): anglesum angle(V1,X,V2)+angle(V3,X,V4) — closeness to pi across configs
    vpairs=list(itertools.combinations('ABCD',2))
    pairpairs=list(itertools.combinations(range(len(vpairs)),2))
    # also same pair twice is meaningless; filter disjoint
    pp=[(a,b) for a,b in pairpairs if not set(vpairs[a])&set(vpairs[b])]
    stats={}
    for ai in range(nalph):
        alpha=torch.tensor(0.15+ai*0.22,device=dev)
        r1=rot(B-A,alpha);r2=rot(D-C,alpha)
        det=r1[:,0]*(-r2[:,1])-(-r2[:,0])*r1[:,1]
        det=torch.where(torch.abs(det)<1e-9,torch.sign(det)*1e-9+1e-9,det)
        rhs=C-A
        t=(rhs[:,0]*(-r2[:,1])-(-r2[:,0])*rhs[:,1])/det
        X=A+t.unsqueeze(-1)*r1
        for a,b in pp:
            v1,v2=vpairs[a];v3,v4=vpairs[b]
            s=angat(verts[v1],X,verts[v2])+angat(verts[v3],X,verts[v4])
            dev_pi=torch.abs(s-np.pi)
            key=(vpairs[a],vpairs[b])
            st=stats.setdefault(key,{'cnt_pi':0,'tot':0,'alphas':set()})
            frac=(dev_pi<1e-5).float().mean().item()
            if frac>0.85:
                st['cnt_pi']+=1;st['alphas'].add(round(alpha.item(),2))
            st['tot']+=1
    return stats

if __name__=='__main__':
    t0=time.time()
    hH=scan_anglesum('harmonic',0,1024,16)
    hG=scan_anglesum('gen',1,1024,16)
    print('pair-pair angle-sum-pi robustness (harm alphas / gen alphas):')
    for k in hH:
        print('%s+%s : harm %d alphas | gen %d'%(k[0],k[1],len(hH[k]['alphas']),len(hG.get(k,{'alphas':set()})['alphas'])))
    pickle.dump({'hH':hH,'hG':hG},open('/tmp/condscan2.pkl','wb'))
    print('time',time.time()-t0)
