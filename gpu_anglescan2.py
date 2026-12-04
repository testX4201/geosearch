"""Angle-relation scan (perp/parallel between connector lines of object pairs) in harmonic/bicentric families.
Different noise structure from incidence scans — orthodiagonal session produced the only non-trivial theorems this way."""
import torch, math, os as _os, time, pickle, itertools
dev='cuda' if torch.cuda.is_available() else 'cpu'
_cd=_os.path.dirname(_os.path.abspath(__file__))
_s=open(_os.path.join(_cd,'gpu_exhaustive.py')).read()
GUARD=chr(10)+'if '+chr(95)+chr(95)+'name'+chr(95)+chr(95)
exec(_s.split('def scan_exhaustive')[0].rsplit('def main',1)[0] if 'def scan_exhaustive' in _s else _s.split(GUARD)[0])
# the above loads everything up to scan_exhaustive (objects builders included)
src2=open(_os.path.join(_cd,'gpu_bicentric.py')).read()
g0=src2.find('def gen_bicentric');g1=src2.find('def main')
exec(src2[g0:g1])

def scan_angles(P2,names,anc,B,thresh=3e-5,minshare=0.92,tag='',nsamp=30000):
    # sample quadruples (i,j,k,l): connector ij vs connector kl — test perpendicular and parallel
    import random
    N=len(names)
    res=[]
    fin=torch.isfinite(P2).all(-1)
    big=(P2*P2).sum(-1).sqrt()<40
    ok0=fin&big
    anc_t=torch.tensor(anc,device=dev)
    random.seed(0)
    seen=set();idxs=[]
    tries=0
    while len(idxs)<nsamp and tries<nsamp*30:
        tries+=1
        t=tuple(sorted(random.sample(range(N),4)))
        if t in seen:continue
        seen.add(t)
        # require pairs disjoint in vertices? allow overlap — noise filtered by share
        idxs.append(t)
    T0=time.time()
    for s in range(0,len(idxs),512):
        ti=torch.tensor(idxs[s:s+512],device=dev)
        aa=P2[:,ti[:,0]];bb=P2[:,ti[:,1]];cc=P2[:,ti[:,2]];dd=P2[:,ti[:,3]]
        d1=bb-aa;d2=dd-cc
        n1=(d1*d1).sum(-1).sqrt().clamp_min(1e-9);n2=(d2*d2).sum(-1).sqrt().clamp_min(1e-9)
        cosv=(d1*d2).sum(-1)/(n1*n2)
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]&ok0[:,ti[:,3]]
        dg=[((x-y)**2).sum(-1)>1e-6 for x,y in[(aa,bb),(cc,dd)]]
        okk=ok&dg[0]&dg[1]
        perp=((cosv.abs()<thresh)&okk).float().mean(0)
        para=(((cosv.abs()-1).abs()<thresh)&okk).float().mean(0)
        for h in torch.nonzero(perp>=minshare).flatten().tolist():
            qq=[int(x)for x in ti[h]]
            u=0
            for x in qq:u|=int(anc_t[x])
            if (u&15)!=15:continue
            res.append((('PERP',)+tuple(sorted((names[qq[0]]+'-'+names[qq[1]],names[qq[2]]+'-'+names[qq[3]]))),float(perp[h])))
        for h in torch.nonzero(para>=minshare).flatten().tolist():
            qq=[int(x)for x in ti[h]]
            u=0
            for x in qq:u|=int(anc_t[x])
            if (u&15)!=15:continue
            res.append((('PARA',)+tuple(sorted((names[qq[0]]+'-'+names[qq[1]],names[qq[2]]+'-'+names[qq[3]]))),float(para[h])))
    print(tag,'angle scan done',time.time()-T0,'hits',len(res),flush=True)
    return res

def main():
    T0=time.time()
    B=8192
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    fams={}
    PB,_=gen_bicentric(B,seed=0)
    fams['bicentric']=PB
    fams['harmonic']=gen_harmonic(B,seed=0)
    torch.manual_seed(1)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    fams['gen']=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    out={}
    for tag,P in fams.items():
        L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
        P3,names,anc=build_bicentric_objects(P,L)
        res=scan_angles(P3,names,anc,B,tag=tag)
        out[tag]={}
        for sig,sh in res:
            out[tag][sig]=max(out[tag].get(sig,0),sh)
        pickle.dump(out,open('/tmp/anglescan_partial.pkl','wb'))
    pickle.dump(out,open('/tmp/anglescan_final.pkl','wb'))
    for fam in ('bicentric','harmonic'):
        hs=out[fam];gs=out['gen']
        only=[(k,v) for k,v in hs.items() if k not in gs]
        print(fam+'-only-angles:',len(only))
        for k,v in sorted(only,key=lambda x:-x[1])[:50]:
            print('%.2f %s'%(v,k))
main()
