"""Conditional family scan: orthodiagonal quadrilaterals — hypothesis-forced incidences.
General-parametrized: A=(a,0),C=(-c,0),B=(0,b),D=(0,-d) — diagonals perpendicular by construction.
Depth-1 aligned enumeration + collinear/concyclic scan. No circle-dependent constructions."""
import torch,itertools,time,sys,pickle
dev='cuda'

def line_pp(p,q):
    a=p[...,1]-q[...,1];b=q[...,0]-p[...,0];c=p[...,0]*q[...,1]-q[...,0]*p[...,1]
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)
def inter_ll(l1,l2):
    cr=torch.cross(l1,l2,dim=-1)
    z=cr[...,2:3].clone()
    z=torch.where(z.abs()<1e-9,torch.full_like(z,float('nan')),z)
    return cr[...,:2]/z
def pt_line(pt,l):return l[...,0]*pt[...,0]+l[...,1]*pt[...,1]+l[...,2]
def proj(pt,l):
    d=pt_line(pt,l)/(l[...,0]**2+l[...,1]**2).clamp_min(1e-9)
    return torch.stack([pt[...,0]-d*l[...,0],pt[...,1]-d*l[...,1]],dim=-1)
def refl(pt,l):
    d=2*pt_line(pt,l)/(l[...,0]**2+l[...,1]**2).clamp_min(1e-9)
    return torch.stack([pt[...,0]-d*l[...,0],pt[...,1]-d*l[...,1]],dim=-1)
def mid(p,q):return (p+q)/2
def orthocenter(p,q,r):
    l1=line_pp(q,r);l2=line_pp(p,r)
    na1,nb1=-l1[...,1],l1[...,0]
    alt1=torch.stack([na1,nb1,-(na1*p[...,0]+nb1*p[...,1])],dim=-1)
    na2,nb2=-l2[...,1],l2[...,0]
    alt2=torch.stack([na2,nb2,-(na2*q[...,0]+nb2*q[...,1])],dim=-1)
    return inter_ll(alt1,alt2)
def centroid(p,q,r):return (p+q+r)/3
def circumcenter(p,q,r):
    d=2*(p[...,0]*(q[...,1]-r[...,1])+q[...,0]*(r[...,1]-p[...,1])+r[...,0]*(p[...,1]-q[...,1]))
    d=torch.where(d.abs()<1e-9,torch.full_like(d,float('nan')),d)
    p2=(p*p).sum(-1);q2=(q*q).sum(-1);r2=(r*r).sum(-1)
    cx=(p2*(q[...,1]-r[...,1])+q2*(r[...,1]-p[...,1])+r2*(p[...,1]-q[...,1]))/d
    cy=(p2*(r[...,0]-q[...,0])+q2*(p[...,0]-r[...,0])+r2*(q[...,0]-p[...,0]))/d
    return torch.stack([cx,cy],dim=-1)
def incenter(p,q,r):
    a=(q-r).pow(2).sum(-1).sqrt();b=(p-r).pow(2).sum(-1).sqrt();c=(p-q).pow(2).sum(-1).sqrt()
    w=(a+b+c).clamp_min(1e-9)
    return (a.unsqueeze(-1)*p+b.unsqueeze(-1)*q+c.unsqueeze(-1)*r)/w.unsqueeze(-1)

def build_objects(P,L):
    """P:(B,4,2) vertices, L:(B,6,3) lines. Returns objects tensor (B,N,2), names, anc bitsets"""
    names=['A','B','C','D'];anc=[1,2,4,8]
    objs=[P[:,0],P[:,1],P[:,2],P[:,3]]
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    ln=['AB','BC','CD','DA','AC','BD']
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    # midpoints of 6 lines
    for k,(i,j) in enumerate(vidx):
        add((P[:,i]+P[:,j])/2,f'mid({ln[k]})',(1<<i)|(1<<j))
    # triangle centers of 4 faces
    faces=[(0,1,2,'ABC'),(1,2,3,'BCD'),(2,3,0,'CDA'),(3,0,1,'DAB')]
    for i,j,k,nm in faces:
        u=(1<<i)|(1<<j)|(1<<k)
        add(centroid(P[:,i],P[:,j],P[:,k]),f'centr({nm})',u)
        add(circumcenter(P[:,i],P[:,j],P[:,k]),f'ccen({nm})',u)
        add(incenter(P[:,i],P[:,j],P[:,k]),f'incen({nm})',u)
    # nontrivial line intersections: opposite sides + diagonals cross
    pairs=[(0,2,'ABxCD'),(1,3,'BCxDA'),(4,5,'ACxBD')]
    for i,j,nm in pairs:
        u=int(anc[vidx[i][0]]|anc[vidx[i][1]]|anc[vidx[j][0]]|anc[vidx[j][1]])
        add(inter_ll(L[:,i],L[:,j]),f'X({nm})',u)
    # projections/reflections of vertices on opposite-ish lines (depth1.5): each vertex onto each nonincident line
    incid={'A':{0,3,4},'B':{0,1,5},'C':{1,2,4},'D':{2,3,5}}
    for vi,vn in enumerate('ABCD'):
        for li in range(6):
            if li in incid[vn]:continue
            if ln[li] in ('AC','BD'):continue
            add(proj(P[:,vi],L[:,li]),f'pr({vn},{ln[li]})',anc[vi]|0)
            if ln[li] not in ('AC','BD'):
                add(refl(P[:,vi],L[:,li]),f'rfl({vn},{ln[li]})',anc[vi]|0)
    return torch.stack(objs,dim=1),names,anc

def scan(P2,names,anc,thresh=4e-5,minshare=0.92):
    N=len(names)
    res=[]
    fin=torch.isfinite(P2).all(-1)
    big=(P2*P2).sum(-1).sqrt()<40
    ok0=fin&big
    anc_t=torch.tensor(anc,device=dev)
    if N*(N-1)*(N-2)//6>8000:
        import random as _r
        _r.seed(1)
        seen=set();idxs=[]
        while len(idxs)<8000:
            t=tuple(sorted(_r.sample(range(N),3)))
            if t not in seen:seen.add(t);idxs.append(t)
    else:
        idxs=list(itertools.combinations(range(N),3))
    tidx=torch.tensor(idxs,device=dev)
    for s in range(0,len(idxs),1024):
        ti=tidx[s:s+1024]
        a=P2[:,ti[:,0]];b=P2[:,ti[:,1]];c=P2[:,ti[:,2]]
        area=(b[...,0]-a[...,0])*(c[...,1]-a[...,1])-(b[...,1]-a[...,1])*(c[...,0]-a[...,0])
        scale=(((b-a)**2).sum(-1).sqrt()*((c-a)**2).sum(-1).sqrt()).clamp_min(1e-9)
        v=(area.abs()/scale<thresh)
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]
        d1=((a-b)**2).sum(-1)>1e-6;d2=((a-c)**2).sum(-1)>1e-6;d3=((b-c)**2).sum(-1)>1e-6
        sh=(v&ok&d1&d2&d3).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            i,j,k=[int(x)for x in ti[h]]
            u=int(anc_t[i]|anc_t[j]|anc_t[k])
            if (u&15)!=15:continue
            res.append(('coll',float(sh[h]),(names[i],names[j],names[k])))
    # concyclic quads
    if N*(N-1)*(N-2)*(N-3)//24>4000:
        import random as _r2
        _r2.seed(2)
        seen2=set();qidxs=[]
        while len(qidxs)<4000:
            t=tuple(sorted(_r2.sample(range(N),4)))
            if t not in seen2:seen2.add(t);qidxs.append(t)
    else:
        qidxs=list(itertools.combinations(range(N),4))
    qidx=torch.tensor(qidxs,device=dev)
    for s in range(0,len(qidxs),256):
        ti=qidx[s:s+256]
        a=P2[:,ti[:,0]];b=P2[:,ti[:,1]];c=P2[:,ti[:,2]];d=P2[:,ti[:,3]]
        cen=circumcenter(a,b,c)
        rad=((a-cen)**2).sum(-1).sqrt()
        dist=(((d-cen)**2).sum(-1).sqrt()-rad).abs()
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]&ok0[:,ti[:,3]]&torch.isfinite(rad)&(rad<60)
        ds=[((x-y)**2).sum(-1)>1e-6 for x,y in[(a,b),(a,c),(a,d),(b,c),(b,d),(c,d)]]
        okk=ok&ds[0]&ds[1]&ds[2]&ds[3]&ds[4]&ds[5]
        # exclude degenerate collinear triples (area small -> huge radius already limited)
        sh=((dist<thresh)&okk).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            qq=[int(x)for x in ti[h]]
            u=0
            for x in qq:u|=int(anc_t[x])
            if (u&15)!=15:continue
            res.append(('concyc',float(sh[h]),tuple(names[x]for x in qq)))
    return res

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 8192
    torch.manual_seed(0)
    # orthodiagonal: A=(a,0),C=(-c,0),B=(0,b),D=(0,-d) with positive params, shuffled convexity
    a=torch.rand(B,device=dev)*2+0.3
    c=torch.rand(B,device=dev)*2+0.3
    bb=torch.rand(B,device=dev)*2+0.3
    d=torch.rand(B,device=dev)*2+0.3
    P=torch.zeros(B,4,2,device=dev)
    P[:,0,0]=a;P[:,2,0]=-c;P[:,1,1]=bb;P[:,3,1]=-d
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P2,names,anc=build_objects(P,L)
    print('objects',len(names),'time',time.time()-T0,flush=True)
    # DEPTH 2: lines through pairs of depth-1 objects, intersected with the 6 base lines + each other (limited)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names2=list(names);anc2=list(anc)
    N1=len(names)
    # select connector sources: mids, centers, X-points
    src=[]
    for i,nm in enumerate(names):
        if len(nm)==1 or nm.startswith(('mid(','ortho(','centr(','ccen(','X(')):
            src.append(i)
    # for pairs involving at least one X or ortho, connect to vertices and intersect with opposite base lines — keep small: connect centers pairwise
    conn=[]
    import itertools as it
    centidx=[i for i,nm in enumerate(names) if nm.startswith(('ortho(','centr(','ccen(','incen('))]
    xidx=[i for i,nm in enumerate(names) if nm.startswith('X(')]
    mididx=[i for i,nm in enumerate(names) if nm.startswith('mid(')]
    # center-center connector lines, intersected with the 6 sides/diagonals
    pairs=list(it.combinations(centidx,2))[:60]
    for i,j in pairs:
        ln2=line_pp(P2[:,i],P2[:,j])
        u=int(anc2[i]|anc2[j])
        for li,lname in enumerate(['AB','BC','CD','DA','AC','BD']):
            xi=inter_ll(ln2,L[:,li])
            objs.append(xi);names2.append(f'X2({names[i]},{names[j]}x{lname})');anc2.append(u)
    # X-point to midpoint connectors intersected with base lines
    for xi in xidx:
        for mi in mididx:
            if xi==mi:continue
            ln2=line_pp(P2[:,xi],P2[:,mi])
            u=int(anc2[xi]|anc2[mi])
            for li,lname in enumerate(['AB','BC','CD','DA','AC','BD']):
                xx=inter_ll(ln2,L[:,li])
                objs.append(xx);names2.append(f'X2({names[xi]},{names[mi]}x{lname})');anc2.append(u)
    P3=torch.stack(objs,dim=1)
    print('depth2 objects',len(names2),'time',time.time()-T0,flush=True)
    res=scan(P3,names2,anc2)
    print('scan done hits',len(res),'time',time.time()-T0,flush=True)
    pickle.dump({'res':res,'names':names2},open('/tmp/gpu_ortho_hits.pkl','wb'))
    seen=set()
    for r in sorted(res,key=lambda x:-x[1])[:80]:
        if r[2] in seen:continue
        seen.add(r[2])
        print('%.2f %s %s'%(r[1],r[0],r[2]))
