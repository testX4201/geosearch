# incidence scan in quasi-harmonic quads: depth-1/2 objects, collinearity + concyc, vs general control
import torch, itertools, time, pickle
dev='cuda'
torch.set_grad_enabled(False)
def genqh(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed+200)
    A=torch.rand(n,2,device=dev,generator=g)-0.5
    B=torch.rand(n,2,device=dev,generator=g)-0.5
    C=torch.rand(n,2,device=dev,generator=g)-0.5
    base=torch.rand(n,2,device=dev,generator=g)-0.5
    direc=torch.rand(n,2,device=dev,generator=g)-0.5
    direc=direc/(direc.norm(dim=-1,keepdim=True)+1e-9)
    def prod(t):
        D=base+t.unsqueeze(-1)*direc
        AB=(A-B).norm(dim=-1);CD=(C-D).norm(dim=-1);BC=(B-C).norm(dim=-1);DA=(D-A).norm(dim=-1)
        return AB*CD-BC*DA
    lo=torch.zeros(n,device=dev);hi=torch.ones(n,device=dev)*3
    for _ in range(60):
        mid=(lo+hi)/2
        pos=prod(mid)>0
        lo=torch.where(pos,lo,mid);hi=torch.where(pos,mid,hi)
    D=base+((lo+hi)/2).unsqueeze(-1)*direc
    P=torch.stack([A,B,C,D],1)
    cen=P.mean(1,keepdim=True)
    ang=torch.atan2(P[:,:,1]-cen[:,:,1],P[:,:,0]-cen[:,:,0])
    order=ang.argsort(1)
    return torch.gather(P,1,order.unsqueeze(-1).expand(-1,-1,2))
def genq(n,seed):
    g=torch.Generator(device=dev).manual_seed(seed)
    P=torch.rand(n,4,2,device=dev,generator=g)*2-0.5
    cen=P.mean(1,keepdim=True)
    ang=torch.atan2(P[:,:,1]-cen[:,:,1],P[:,:,0]-cen[:,:,0])
    order=ang.argsort(1)
    return torch.gather(P,1,order.unsqueeze(-1).expand(-1,-1,2))
def lineinter(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    cross=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]
    cross=torch.where(cross.abs()<1e-12,torch.ones_like(cross)*1e-12,cross)
    t=((P3-P1)[:,0]*d2[:,1]-(P3-P1)[:,1]*d2[:,0])/cross
    return P1+t.unsqueeze(-1)*d1
def proj(Pt,L1,L2):
    d=L2-L1
    dn=d/(d.norm(dim=-1,keepdim=True)+1e-12)
    t=((Pt-L1)*dn).sum(-1,keepdim=True)
    return L1+t*dn
def build_objects(V):
    # returns dict of batched points: vertices, diagonal intersection, midpoints, feet
    Va,Vb,Vc,Vd=V[:,0],V[:,1],V[:,2],V[:,3]
    objs={'A':Va,'B':Vb,'C':Vc,'D':Vd}
    objs['P']=lineinter(Va,Vc,Vb,Vd)  # diagonal intersection
    objs['Q']=lineinter(Va,Vb,Vc,Vd)  # ABxCD
    objs['R']=lineinter(Vb,Vc,Va,Vd)  # BCxAD
    for nm,(u,v) in [('mAB',(Va,Vb)),('mBC',(Vb,Vc)),('mCD',(Vc,Vd)),('mDA',(Vd,Va)),('mAC',(Va,Vc)),('mBD',(Vb,Vd))]:
        objs[nm]=(u+v)/2
    # feet of vertices on opposite sides
    objs['fAcd']=proj(Va,Vc,Vd);objs['fBcd']=proj(Vb,Vc,Vd)
    objs['fCab']=proj(Vc,Va,Vb);objs['fDab']=proj(Vd,Va,Vb)
    objs['fAbc']=proj(Va,Vb,Vc);objs['fDbc']=proj(Vd,Vb,Vc)
    objs['fBad']=proj(Vb,Va,Vd);objs['fCad']=proj(Vc,Va,Vd)
    # depth-2: connectors of key depth-1 points intersected
    pairs=[('mAB','mCD'),('mBC','mDA'),('P','mAC'),('P','mBD'),('Q','R'),('mAC','mBD')]
    conns={}
    for n1,n2 in pairs:
        conns[(n1,n2)]=(objs[n1],objs[n2])
    ks=list(conns.keys())
    for i in range(len(ks)):
        for j in range(i+1,len(ks)):
            n1,n2=ks[i];n3,n4=ks[j]
            objs['x'+n1+n2+n3+n4]=lineinter(objs[n1],objs[n2],objs[n3],objs[n4])
    # diagonal-midpoint connector intersections with side-connectors
    objs['xPm']=lineinter(objs['P'],objs['mAC'],objs['mAB'],objs['mCD'])
    objs['xPm2']=lineinter(objs['P'],objs['mBD'],objs['mBC'],objs['mDA'])
    return objs
def scan(gen,name,nseeds=3,nq=250):
    t0=time.time()
    hits=[]
    coll=defaultdict=list if False else None
    results={}
    for seed in range(nseeds):
        V=gen(nq,seed)
        objs=build_objects(V)
        keys=list(objs.keys())
        scale=(V.max(dim=1).values-V.min(dim=1).values).norm(dim=-1)+1e-9
        for k1,k2,k3 in itertools.combinations(keys,3):
            P1,P2,P3=objs[k1],objs[k2],objs[k3]
            area=((P2-P1)[:,0]*(P3-P1)[:,1]-(P2-P1)*torch.zeros(1,device=dev) if False else (P2-P1)[:,0]*(P3-P1)[:,1]-(P2-P1)[:,1]*(P3-P1)[:,0]).abs()/scale
            fr=(area<2e-2).float().mean().item()  # loose threshold for scan; verify exact later
            key=(k1,k2,k3)
            results.setdefault(key,[]).append(fr)
    # aggregate: mean fraction across seeds
    agg={k:sum(v)/len(v) for k,v in results.items()}
    pickle.dump(agg,open('/tmp/qhinc2_%s.pkl'%name,'wb'))
    print('qhinc2',name,'done in',round(time.time()-t0),'combos',len(agg),flush=True)
    return agg
t0=time.time()
aggqh=scan(genqh,'qh')
aggen=scan(genq,'gen')
# diff: quasi-harmonic-specific collinearities
print('QH-SPECIFIC collinearities (qh-frac - gen-frac > 0.5):',flush=True)
found=0
for k in aggqh:
    d=aggqh[k]-aggen.get(k,0)
    if d>0.5 and aggqh[k]>0.7:
        print('  ',k,'qh',round(aggqh[k],2),'gen',round(aggen.get(k,0),2),flush=True)
        found+=1
print('total qh-specific:',found,flush=True)
print('ALLDONE',round(time.time()-t0),flush=True)
