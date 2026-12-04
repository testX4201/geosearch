"""Depth-2 exhaustive aligned enumeration over cyclic quadrilaterals."""
import torch,itertools,time,sys,pickle
import numpy as np
dev='cuda'

def line_pp(p,q):
    a=p[...,1]-q[...,1];b=q[...,0]-p[...,0];c=p[...,0]*q[...,1]-q[...,0]*p[...,1]
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)
def inter_ll(l1,l2):
    a1,b1,c1=l1[...,0],l1[...,1],l1[...,2];a2,b2,c2=l2[...,0],l2[...,1],l2[...,2]
    x=b1*c2-b2*c1;y=c1*a2-c2*a1;w=a1*b2-a2*b1
    w=torch.where(w.abs()<1e-8,torch.full_like(w,1e-8),w)
    return torch.stack([x/w,y/w],dim=-1)
def circ3(p,q,r):
    d=2*(p[...,0]*(q[...,1]-r[...,1])+q[...,0]*(r[...,1]-p[...,1])+r[...,0]*(p[...,1]-q[...,1]))
    d=torch.where(d.abs()<1e-9,torch.full_like(d,1e-9),d)
    p2=(p*p).sum(-1);q2=(q*q).sum(-1);r2=(r*r).sum(-1)
    ux=(p2*(q[...,1]-r[...,1])+q2*(r[...,1]-p[...,1])+r2*(p[...,1]-q[...,1]))/d
    uy=(p2*(r[...,0]-q[...,0])+q2*(p[...,0]-r[...,0])+r2*(q[...,0]-p[...,0]))/d
    c=torch.stack([ux,uy],dim=-1)
    return c,((c-p)**2).sum(-1).sqrt()
def ortho3(p,q,r):
    d1=r-q;d2=r-p
    a1=torch.stack([-d1[...,1],d1[...,0]],dim=-1);a2=torch.stack([-d2[...,1],d2[...,0]],dim=-1)
    return inter_ll(line_pp(p,p+a1),line_pp(q,q+a2))
def incenter3(p,q,r):
    a=((q-r)**2).sum(-1).sqrt();b=((p-r)**2).sum(-1).sqrt();c=((p-q)**2).sum(-1).sqrt()
    return (a.unsqueeze(-1)*p+b.unsqueeze(-1)*q+c.unsqueeze(-1)*r)/(a+b+c).clamp_min(1e-9).unsqueeze(-1)
def proj(pt,ln):
    a,b,c=ln[...,0],ln[...,1],ln[...,2]
    d=(a*pt[...,0]+b*pt[...,1]+c)/(a*a+b*b).clamp_min(1e-9)
    return pt-torch.stack([d*a,d*b],dim=-1)
def refl(pt,ln):
    a,b,c=ln[...,0],ln[...,1],ln[...,2]
    d=(a*pt[...,0]+b*pt[...,1]+c)/(a*a+b*b).clamp_min(1e-9)
    return pt-2*torch.stack([d*a,d*b],dim=-1)

def build_depth1(P,L):
    objs=[];names=[];anc=[]
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    for i in range(4):add(P[:,i],'ABCD'[i],1<<i)
    for i,j in itertools.combinations(range(4),2):
        add((P[:,i]+P[:,j])/2,'mid(%s%s)'%('ABCD'[i],'ABCD'[j]),(1<<i)|(1<<j))
    for tri in itertools.combinations(range(4),3):
        i,j,k=tri
        nm=''.join('ABCD'[x] for x in tri)
        an=(1<<i)|(1<<j)|(1<<k)
        add(ortho3(P[:,i],P[:,j],P[:,k]),'ortho('+nm+')',an)
        add(incenter3(P[:,i],P[:,j],P[:,k]),'incen('+nm+')',an)
        add((P[:,i]+P[:,j]+P[:,k])/3,'centr('+nm+')',an)
        cc,_=circ3(P[:,i],P[:,j],P[:,k])
        add(cc,'ccen('+nm+')',an)
    lnames=['AB','BC','CD','DA','AC','BD']
    vfirst=(0,1,2,3,0,1);vsecond=(1,2,3,0,2,3)
    for i,j in itertools.combinations(range(6),2):
        lv1=(1<<vfirst[i])|(1<<vsecond[i]);lv2=(1<<vfirst[j])|(1<<vsecond[j])
        if lv1&lv2:continue
        add(inter_ll(L[:,i],L[:,j]),'inter('+lnames[i]+','+lnames[j]+')',lv1|lv2)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    for v in range(4):
        for li in range(6):
            if v in vidx[li]:continue
            lv=(1<<vidx[li][0])|(1<<vidx[li][1])
            add(proj(P[:,v],L[:,li]),'proj(%s,%s)'%('ABCD'[v],lnames[li]),(1<<v)|lv)
            add(refl(P[:,v],L[:,li]),'refl(%s,%s)'%('ABCD'[v],lnames[li]),(1<<v)|lv)
    P1=torch.stack(objs,dim=1)
    return P1,names,anc

def normalize_rows(v):
    return v/v.norm(dim=-1,keepdim=True).clamp_min(1e-9)

def build_depth2(P,L):
    P1,names,anc=build_depth1(P,L)
    objs=[P1[:,i] for i in range(P1.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    for i,j,side in [(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(3,0,'DA'),(0,2,'AC'),(1,3,'BD')]:
        m=normalize_rows(P[:,i]+P[:,j])
        add(m,'arcmid+'+side,(1<<i)|(1<<j))
        add(-m,'arcmid-'+side,(1<<i)|(1<<j))
    face_idx={}
    for k,nm in enumerate(names):
        for ty in ('incen','ortho','centr','ccen'):
            if nm.startswith(ty+'('):
                face_idx[(ty,nm[len(ty)+1:-1])]=k
    opp={'A':'BCD','B':'ACD','C':'ABD','D':'ABC'}
    verts=['A','B','C','D']
    for ty in ('incen','ortho','centr'):
        for a in range(4):
            for b in range(a+1,4):
                v1,v2=verts[a],verts[b]
                k1=face_idx.get((ty,opp[v1]));k2=face_idx.get((ty,opp[v2]))
                if k1 is None or k2 is None:continue
                va='ABCD'.index(v1);vb='ABCD'.index(v2)
                l1=line_pp(P1[:,va],P1[:,k1])
                l2=line_pp(P1[:,vb],P1[:,k2])
                add(inter_ll(l1,l2),'r%s(%s%s)'%(ty[0],v1,v2),(1<<va)|(1<<vb)|anc[k1]|anc[k2])
    for ty in ('incen','ortho','centr'):
        for v in 'ABCD':
            key=(ty,opp[v])
            if key not in face_idx:continue
            va='ABCD'.index(v)
            k=face_idx[key]
            d=P1[:,k]-P1[:,va]
            f=P1[:,va]
            AA=(d*d).sum(-1).clamp_min(1e-12);BB=2*(f*d).sum(-1);CC=(f*f).sum(-1)-1
            disc=(BB*BB-4*AA*CC).clamp_min(0.)
            sq=disc.sqrt()
            t1=(-BB+sq)/(2*AA);t2=(-BB-sq)/(2*AA)
            x1=f+t1.unsqueeze(-1)*d;x2=f+t2.unsqueeze(-1)*d
            d1=((x1-f)**2).sum(-1)
            pick=torch.where((d1>1e-6).unsqueeze(-1),x1,x2)
            add(pick,'sec(%s,%s)'%(v,ty),(1<<va)|anc[k])
    P2=torch.stack(objs,dim=1)
    return P2,names,anc

def scan_fast(P1,names,anc,thresh=4e-5,minshare=0.9,chunk=512):
    B,N,_=P1.shape
    finite=torch.isfinite(P1).all(-1)
    anc_t=torch.tensor(anc,device=dev)
    results=[]
    T0=time.time()
    trip=[t for t in itertools.combinations(range(N),3) if not (t[0]<4 and t[1]<4 and t[2]<4)]
    print('triples:',len(trip),flush=True)
    tidx=torch.tensor(trip,device=dev)
    for s in range(0,len(trip),chunk):
        idx=tidx[s:s+chunk]
        a=P1[:,idx[:,0]];b=P1[:,idx[:,1]];c=P1[:,idx[:,2]]
        v1=b-a;v2=c-a
        cr=(v1[...,0]*v2[...,1]-v1[...,1]*v2[...,0]).abs()
        nv=((v1*v1).sum(-1).sqrt()*(v2*v2).sum(-1).sqrt()).clamp_min(1e-9)
        sc=cr/nv
        dist=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),((a-c)**2).sum(-1))
        fin=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]
        ok=(sc<thresh)&fin&(dist>1e-4)&(nv>1e-3)
        shares=ok.float().mean(0)
        ai=anc_t[idx[:,0]];aj=anc_t[idx[:,1]];ak=anc_t[idx[:,2]]
        u=(ai|aj|ak).cpu().numpy()
        for t_i in torch.nonzero(shares>=minshare).flatten().tolist():
            if (int(u[t_i])&15)==15:
                results.append(('coll',tuple(int(x) for x in idx[t_i]),float(shares[t_i]),(names[int(idx[t_i,0])],names[int(idx[t_i,1])],names[int(idx[t_i,2])])))
    print('coll hits:',len(results),'time',time.time()-T0,flush=True)
    quad=[t for t in itertools.combinations(range(N),4) if sum(1 for x in t if x>=4)>=2]
    print('quadruples:',len(quad),flush=True)
    qidx=torch.tensor(quad,device=dev)
    for s in range(0,len(quad),chunk//2):
        idx=qidx[s:s+chunk//2]
        a=P1[:,idx[:,0]];b=P1[:,idx[:,1]];c=P1[:,idx[:,2]];d=P1[:,idx[:,3]]
        cen,rad=circ3(a,b,c)
        err=(((d-cen)**2).sum(-1).sqrt()-rad).abs()/rad.clamp_min(1e-6)
        fin=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]&finite[:,idx[:,3]]
        d2s=[((x-y)**2).sum(-1) for x,y in [(a,b),(a,c),(a,d),(b,c),(b,d),(c,d)]]
        dist=torch.minimum(torch.minimum(torch.minimum(d2s[0],d2s[1]),torch.minimum(d2s[2],d2s[3])),torch.minimum(d2s[4],d2s[5]))
        onunit=torch.minimum(torch.minimum(((a*a).sum(-1)-1).abs(),((b*b).sum(-1)-1).abs()),torch.minimum(((c*c).sum(-1)-1).abs(),((d*d).sum(-1)-1).abs()))
        ncirc=(cen[...,0]**2+cen[...,1]**2<1e-6)&((rad-1).abs()<1e-4)
        ok=(err<thresh)&fin&(dist>1e-4)&(rad<50)&(rad>1e-4)&(~ncirc)
        shares=ok.float().mean(0)
        ai=anc_t[idx[:,0]];aj=anc_t[idx[:,1]];ak=anc_t[idx[:,2]];am=anc_t[idx[:,3]]
        u=(ai|aj|ak|am).cpu().numpy()
        for t_i in torch.nonzero(shares>=minshare).flatten().tolist():
            if (int(u[t_i])&15)==15:
                results.append(('conc',tuple(int(x) for x in idx[t_i]),float(shares[t_i]),(names[int(idx[t_i,0])],names[int(idx[t_i,1])],names[int(idx[t_i,2])],names[int(idx[t_i,3])])))
        if s%(chunk*160)==0:print('quad progress',s,'time',time.time()-T0,flush=True)
    return results

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 4096
    torch.manual_seed(0)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P2,names,anc=build_depth2(P,L)
    print('depth-2 objects:',len(names),flush=True)
    res=scan_fast(P2,names,anc)
    print('done in',time.time()-T0,'hits',len(res),flush=True)
    pickle.dump({'res':res,'names':names},open('/tmp/gpu_enum2_hits.pkl','wb'))
    for r in sorted(res,key=lambda x:-x[2])[:100]:
        print('%.2f'%r[2],r[0],' | '.join(r[3]))
