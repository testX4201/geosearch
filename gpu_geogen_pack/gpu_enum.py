"""Exhaustive aligned-index GPU enumeration: depth-1 construction closure over cyclic quads.
Key inversion: object indices aligned across batch; test each index-pattern across ALL configs."""
import torch,itertools,time,sys
import numpy as np
dev='cuda';dt=torch.float32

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
    """P: (B,4,2) vertices, L: (B,6,3) lines. Returns (B,Nobj,2) objects, names list, ancestor bitsets."""
    B=P.shape[0]
    objs=[];names=[];anc=[]
    def add(pts_tensor,nm,an):
        objs.append(pts_tensor);names.append(nm);anc.append(an)
    # vertices themselves idx 0-3
    for i in range(4):add(P[:,i],'ABCD'[i],1<<i)
    # midpoints of all vertex pairs
    for i,j in itertools.combinations(range(4),2):
        add((P[:,i]+P[:,j])/2,'mid(%s%s)'%('ABCD'[i],'ABCD'[j]),(1<<i)|(1<<j))
    # centers of 4 face triangles
    for tri in itertools.combinations(range(4),3):
        i,j,k=tri
        nm=''.join('ABCD'[x] for x in tri)
        an=(1<<i)|(1<<j)|(1<<k)
        add(ortho3(P[:,i],P[:,j],P[:,k]),'ortho('+nm+')',an)
        add(incenter3(P[:,i],P[:,j],P[:,k]),'incen('+nm+')',an)
        add((P[:,i]+P[:,j]+P[:,k])/3,'centr('+nm+')',an)
        cc,_=circ3(P[:,i],P[:,j],P[:,k])
        add(cc,'ccen('+nm+')',an)
    # intersections of all line pairs
    lnames=['AB','BC','CD','DA','AC','BD']
    for i,j in itertools.combinations(range(6),2):
        lv1=(1<<((0,1,2,3,0,1)[i]))|(1<<((1,2,3,0,2,3)[i]))
        lv2=(1<<((0,1,2,3,0,1)[j]))|(1<<((1,2,3,0,2,3)[j]))
        if lv1&lv2:continue  # adjacent lines share a vertex -> degenerate intersection
        add(inter_ll(L[:,i],L[:,j]),'inter('+lnames[i]+','+lnames[j]+')',lv1|lv2)
    # projections and reflections of vertices on lines (skip incident)
    incid=[{0,1},{1,2},{2,3},{0,3},{0,2},{1,3}]  # line li incident vertices
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    for v in range(4):
        for li in range(6):
            if v in vidx[li]:continue
            lv=(1<<vidx[li][0])|(1<<vidx[li][1])
            add(proj(P[:,v],L[:,li]),'proj(%s,%s)'%('ABCD'[v],lnames[li]),(1<<v)|lv)
            add(refl(P[:,v],L[:,li]),'refl(%s,%s)'%('ABCD'[v],lnames[li]),(1<<v)|lv)
    P1=torch.stack(objs,dim=1)  # (B,N,2)
    return P1,names,anc

def scan_aligned(P1,names,anc,thresh=4e-5,minshare=0.5):
    """Test collinear triples + concyclic quads across batch; hit must hold in >= minshare of configs."""
    B,N,_=P1.shape
    finite=torch.isfinite(P1).all(-1)
    results=[]
    anc_t=torch.tensor(anc,device=dev)
    # collinear triples: require at least one non-vertex
    for i,j,k in itertools.combinations(range(N),3):
        if i<4 and j<4 and k<4:continue
        a,b,c=P1[:,i],P1[:,j],P1[:,k]
        v1=b-a;v2=c-a
        cr=(v1[...,0]*v2[...,1]-v1[...,1]*v2[...,0]).abs()
        nv=((v1*v1).sum(-1).sqrt()*(v2*v2).sum(-1).sqrt()).clamp_min(1e-9)
        sc=cr/nv
        distinct=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),((a-c)**2).sum(-1))>1e-4
        ok=(sc<thresh)&finite[:,i]&finite[:,j]&finite[:,k]&distinct&(nv>1e-3)
        ai,aj,ak=anc_t[i],anc_t[j],anc_t[k]
        u=int(ai|aj|ak)
        share=float(ok.float().mean())
        if share>=minshare and (u&15)==15:
            results.append(('coll',(i,j,k),share,(names[i],names[j],names[k])))
    # concyclic quadruples: require at least two non-vertices
    for i,j,k,m in itertools.combinations(range(N),4):
        nonvert=sum(1 for x in (i,j,k,m) if x>=4)
        if nonvert<2:continue
        a,b,c,d=P1[:,i],P1[:,j],P1[:,k],P1[:,m]
        cen,rad=circ3(a,b,c)
        err=(((d-cen)**2).sum(-1).sqrt()-rad).abs()/rad.clamp_min(1e-6)
        fin=finite[:,i]&finite[:,j]&finite[:,k]&finite[:,m]
        distinct=torch.minimum(torch.minimum(((a-b)**2).sum(-1),((b-c)**2).sum(-1)),torch.minimum(((a-d)**2).sum(-1),((c-d)**2).sum(-1)))>1e-4
        ok=(err<thresh)&fin&distinct&(rad<50)&(rad>1e-4)
        ai,aj,ak,am=anc_t[i],anc_t[j],anc_t[k],anc_t[m]
        u=int(ai|aj|ak|am)
        share=float(ok.float().mean())
        if share>=minshare and (u&15)==15:
            results.append(('conc',(i,j,k,m),share,(names[i],names[j],names[k],names[m])))
    return results

if __name__=='__main__':
    t0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 2048
    torch.manual_seed(0)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    lnames=['AB','BC','CD','DA','AC','BD']
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P1,names,anc=build_depth1(P,L)
    print('depth-1 objects:',len(names),'in',time.time()-t0,'s')
    res=scan_aligned(P1,names,anc)
    print('scan done in',time.time()-t0,'s — hits:',len(res))
    import pickle
    pickle.dump({'res':res,'names':names},open('/tmp/gpu_enum_hits.pkl','wb'))
    for r in sorted(res,key=lambda x:-x[2])[:60]:
        print('%.2f'%r[2],r[0],' | '.join(r[3]))
