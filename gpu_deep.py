"""Deep random search: construction grammar includes circles/tangents. Luck-driven, T4-scale."""
import torch,time,sys,pickle,random
import numpy as np
dev='cuda'
torch.backends.cuda.matmul.allow_tf32=True

def line_pp(p,q):
    a=p[...,1]-q[...,1];b=q[...,0]-p[...,0];c=p[...,0]*q[...,1]-q[...,0]*p[...,1]
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)
def inter_ll(l1,l2):
    cr=torch.cross(l1,l2,dim=-1)
    z=cr[...,2:3].clone();z=torch.where(z.abs()<1e-9,torch.full_like(z,float('nan')),z)
    return cr[...,:2]/z
def pt_line(pt,l):
    return l[...,0]*pt[...,0]+l[...,1]*pt[...,1]+l[...,2]
def proj(pt,l):
    d=pt_line(pt,l)/(l[...,0]**2+l[...,1]**2).clamp_min(1e-9)
    return torch.stack([pt[...,0]-d*l[...,0],pt[...,1]-d*l[...,1]],dim=-1)
def refl(pt,l):
    d=2*pt_line(pt,l)/(l[...,0]**2+l[...,1]**2).clamp_min(1e-9)
    return torch.stack([pt[...,0]-d*l[...,0],pt[...,1]-d*l[...,1]],dim=-1)
def mid(p,q):return (p+q)/2
def circ3(p,q,r):
    d=2*(p[...,0]*(q[...,1]-r[...,1])+q[...,0]*(r[...,1]-p[...,1])+r[...,0]*(p[...,1]-q[...,1]))
    d=torch.where(d.abs()<1e-9,torch.full_like(d,float('nan')),d)
    p2=(p*p).sum(-1);q2=(q*q).sum(-1);r2=(r*r).sum(-1)
    cx=(p2*(q[...,1]-r[...,1])+q2*(r[...,1]-p[...,1])+r2*(p[...,1]-q[...,1]))/d
    cy=(p2*(r[...,0]-q[...,0])+q2*(p[...,0]-r[...,0])+r2*(q[...,0]-p[...,0]))/d
    cen=torch.stack([cx,cy],dim=-1)
    rad=((p-cen)**2).sum(-1).sqrt()
    return cen,rad
def ortho(p,q,r):return p+q+r-2*proj(p,line_pp(q,r))*0+ (p+q+r) - torch.stack([torch.zeros_like(p[...,0])]*2,dim=-1)  # unused
def orthocenter(p,q,r):
    # intersection of two altitudes
    l1=line_pp(q,r);l2=line_pp(p,r)
    # altitude from p: line through p perpendicular to qr: direction (l1.a,l1.b)
    a1,b1=l1[...,0],l1[...,1]
    na1,nb1=-b1,a1
    alt1=torch.stack([na1,nb1,-(na1*p[...,0]+nb1*p[...,1])],dim=-1)
    a2,b2=l2[...,0],l2[...,1]
    na2,nb2=-b2,a2
    alt2=torch.stack([na2,nb2,-(na2*q[...,0]+nb2*q[...,1])],dim=-1)
    return inter_ll(alt1,alt2)
def tangent_at(pt,cen):
    d=pt-cen
    a,b=d[...,0],d[...,1]
    c=-(a*pt[...,0]+b*pt[...,1])
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)
def circ_line_inter2(cen,rad,pt,l):
    # second intersection of line l (through point pt which is on circle) with circle: use projection reflection trick
    f=proj(cen,l)
    return 2*f-pt
def circ_circ_inter(cen1,r1,cen2,r2):
    # radical axis line then intersect with circle1; returns both intersections approx via quadratic
    d=cen2-cen1
    dd=(d*d).sum(-1).clamp_min(1e-9)
    a=((r1*r1-r2*r2)/dd + 1)/2
    h2=(r1*r1/dd - a*a)
    h2=torch.where(h2<0,torch.full_like(h2,float('nan')),h2)
    m=cen1+a.unsqueeze(-1)*d
    h=h2.sqrt().clamp_min(0)
    perp=torch.stack([-d[...,1],d[...,0]],dim=-1)/dd.sqrt().unsqueeze(-1)
    off=h.unsqueeze(-1)*perp
    return m+off,m-off

def ridx(n,recent_bias=0.55):
    # recency-weighted random index: favors last objects
    if random.random()<recent_bias and n>4:
        return n-1-random.randrange(min(6,n))
    return random.randrange(n)
def rsample(n,k):
    s=set()
    while len(s)<k:s.add(ridx(n))
    return list(s)

def run_batch(B,depth=10,ncirc=6,nlin=6,seed=0):
    torch.manual_seed(seed)
    g=torch.Generator(device=dev).manual_seed(seed)
    ang=torch.sort(torch.rand(B,4,device=dev,generator=g)*6.283185307,dim=1).values
    pts=[torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)[:,i] for i in range(4)]
    names=['A','B','C','D']
    vidx=[(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(3,0,'DA'),(0,2,'AC'),(1,3,'BD')]
    lins=[line_pp(pts[i],pts[j]) for i,j,_ in vidx]
    lnames=[nm for _,_,nm in vidx]
    # main circle
    ccens=[torch.zeros(B,2,device=dev)];crads=[torch.ones(B,device=dev)];cnames=['O0']
    # tangent lines at vertices
    for i in range(4):
        pi=pts[i]
        lins.append(torch.stack([pi[...,0],pi[...,1],-torch.ones_like(pi[...,0])],dim=-1))
        lnames.append('tang'+names[i])
    hist=[]
    npt=4
    for step in range(depth):
        op=random.choice(['mid','inter','proj','refl','ortho','ccen','tanint','cl2','cci','arcmidir'])
        np_=len(pts);nl=len(lins);nc=len(ccens)
        try:
            if op=='mid' and np_>=2:
                i,j=rsample(np_,2)
                pts.append(mid(pts[i],pts[j]));names.append(f'mid({names[i]},{names[j]})')
            elif op=='inter' and nl>=2:
                i,j=rsample(nl,2)
                pts.append(inter_ll(lins[i],lins[j]));names.append(f'X({lnames[i]},{lnames[j]})')
            elif op=='proj' and np_>=1 and nl>=1:
                i=ridx(np_);j=ridx(nl)
                pts.append(proj(pts[i],lins[j]));names.append(f'pr({names[i]},{lnames[j]})')
            elif op=='refl' and np_>=1 and nl>=1:
                i=ridx(np_);j=ridx(nl)
                pts.append(refl(pts[i],lins[j]));names.append(f'rfl({names[i]},{lnames[j]})')
            elif op=='ortho' and np_>=3:
                i,j,k=rsample(np_,3)
                pts.append(orthocenter(pts[i],pts[j],pts[k]));names.append(f'orth({names[i]}{names[j]}{names[k]})')
            elif op=='ccen' and np_>=3 and len(ccens)<ncirc+1:
                i,j,k=rsample(np_,3)
                cen,rad=circ3(pts[i],pts[j],pts[k])
                ccens.append(cen);crads.append(rad);cnames.append(f'c({names[i]}{names[j]}{names[k]})')
            elif op=='tanint' and len(ccens)>=1:
                ci=random.randrange(len(ccens))
                # pick point on circle? approximate: pick a construction point, take tangent at its closest circle point — skip unless pt on circle; instead intersect tangents at two random points ON circle: need points known on circle. simplified: skip
                pass
            elif op=='cl2' and len(ccens)>=1 and nl>=1 and np_>=1:
                ci=ridx(len(ccens));li=ridx(nl);pi=ridx(np_)
                # only meaningful if pt on circle and on line; approximate anyway (noise-tolerant scan rejects)
                pts.append(circ_line_inter2(ccens[ci],crads[ci],pts[pi],lins[li]));names.append(f'cl2({names[pi]},{lnames[li]},{cnames[ci]})')
            elif op=='cci' and len(ccens)>=2:
                i,j=rsample(len(ccens),2)
                p1,p2=circ_circ_inter(ccens[i],crads[i],ccens[j],crads[j])
                pts.append(p1);names.append(f'cc1({cnames[i]},{cnames[j]})')
                pts.append(p2);names.append(f'cc2({cnames[i]},{cnames[j]})')
        except Exception:
            pass
        # occasionally add connector lines and tangent lines
        if random.random()<0.5 and len(pts)>=2 and len(lins)<30:
            i,j=rsample(len(pts),2)
            lins.append(line_pp(pts[i],pts[j]));lnames.append(f'L({names[i]},{names[j]})')
        if random.random()<0.35 and len(ccens)>=1:
            ci=ridx(len(ccens));pi=ridx(len(pts))
            # tangent at point assumed on circle ci
            lins.append(tangent_at(pts[pi],ccens[ci]));lnames.append(f'tg({names[pi]},{cnames[ci]})')
    # clean mask: which points may appear in final statements
    clean=[]
    for i,nm in enumerate(names):
        if len(nm)==1 or nm.startswith(('X(','orth(','cc1(','cc2(')):
            clean.append(True)
        else:
            clean.append(False)
    return pts,names,lins,lnames,ccens,crads,cnames,clean

def scan(B,pts,names,lins,lnames,ccens,crads,cnames,clean=None,thresh=3e-5,minshare=0.97):
    # aligned scan: collinearity triples + point-on-circle + point-on-tangent-ish via line incidence
    res=[]
    npt=len(pts)
    P=torch.stack(pts,dim=1)  # (B,npt,2)
    fin=torch.isfinite(P).all(-1)
    big=(P*P).sum(-1).sqrt()<30
    ok0=fin&big
    # collinearity: sample random triples many times
    import itertools
    base_idx=range(npt) if clean is None else [i for i in range(npt) if clean[i]]
    idxs=list(itertools.combinations(base_idx,3))
    random.shuffle(idxs)
    idxs=idxs[:6000]
    for t0 in range(0,len(idxs),512):
        batch=idxs[t0:t0+512]
        ti=torch.tensor(batch,device=dev)
        a=P[:,ti[:,0]];b=P[:,ti[:,1]];c=P[:,ti[:,2]]
        area=(b[...,0]-a[...,0])*(c[...,1]-a[...,1])-(b[...,1]-a[...,1])*(c[...,0]-a[...,0])
        scale=(((b-a)**2).sum(-1).sqrt()*((c-a)**2).sum(-1).sqrt()).clamp_min(1e-9)
        v=(area.abs()/scale<thresh)
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]
        # distinctness
        d1=((a-b)**2).sum(-1)>1e-6;d2=((a-c)**2).sum(-1)>1e-6;d3=((b-c)**2).sum(-1)>1e-6
        sh=(v&ok&d1&d2&d3).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            i,j,k=batch[h]
            res.append(('coll',float(sh[h]),(names[i],names[j],names[k])))
    # concyclicity quads (sampled)
    qidx=list(itertools.combinations(base_idx,4))
    random.shuffle(qidx)
    qidx=qidx[:4000]
    for t0 in range(0,len(qidx),256):
        batch=qidx[t0:t0+256]
        ti=torch.tensor(batch,device=dev)
        a=P[:,ti[:,0]];b=P[:,ti[:,1]];c=P[:,ti[:,2]];d=P[:,ti[:,3]]
        cen,rad=circ3(a,b,c)
        dist=(((d-cen)**2).sum(-1).sqrt()-rad).abs()
        ok=ok0[:,ti[:,0]]&ok0[:,ti[:,1]]&ok0[:,ti[:,2]]&ok0[:,ti[:,3]]&torch.isfinite(rad)
        dd1=((a-b)**2).sum(-1)>1e-6;dd2=((a-c)**2).sum(-1)>1e-6;dd3=((b-c)**2).sum(-1)>1e-6;dd4=((a-d)**2).sum(-1)>1e-6;dd5=((b-d)**2).sum(-1)>1e-6;dd6=((c-d)**2).sum(-1)>1e-6
        sh=((dist<thresh)&ok&dd1&dd2&dd3&dd4&dd5&dd6).float().mean(0)
        for h in torch.nonzero(sh>=minshare).flatten().tolist():
            i,j,k,l=batch[h]
            res.append(('concyc',float(sh[h]),(names[i],names[j],names[k],names[l])))
    # concurrency: triples of lines concurrent (sampled)
    nl=len(lins)
    if nl>=3:
        L=torch.stack(lins,dim=1)  # (B,nl,3)
        lfin=torch.isfinite(L).all(-1)
        li3=list(itertools.combinations(range(nl),3))
        random.shuffle(li3)
        li3=li3[:3000]
        for t0 in range(0,len(li3),512):
            batch=li3[t0:t0+512]
            ti=torch.tensor(batch,device=dev)
            l1=L[:,ti[:,0]];l2=L[:,ti[:,1]];l3=L[:,ti[:,2]]
            det=(l1[...,0]*(l2[...,1]*l3[...,2]-l3[...,1]*l2[...,2])
                -l1[...,1]*(l2[...,0]*l3[...,2]-l3[...,0]*l2[...,2])
                +l1[...,2]*(l2[...,0]*l3[...,1]-l3[...,0]*l2[...,1]))
            ok=lfin[:,ti[:,0]]&lfin[:,ti[:,1]]&lfin[:,ti[:,2]]
            # exclude parallel-degenerate: pairwise intersections finite
            x12=torch.cross(l1,l2,dim=-1);x13=torch.cross(l1,l3,dim=-1);x23=torch.cross(l2,l3,dim=-1)
            finx=(x12[...,2].abs()>1e-7)&(x13[...,2].abs()>1e-7)&(x23[...,2].abs()>1e-7)
            sh=((det.abs()<thresh)&ok&finx).float().mean(0)
            for h in torch.nonzero(sh>=minshare).flatten().tolist():
                i,j,k=batch[h]
                res.append(('concur',float(sh[h]),(lnames[i],lnames[j],lnames[k])))
    # tangency incidence: constructed point on tangent line of a constructed circle at another constructed point (already in lines as tg() — covered by concurrency?). direct scan: dist from pt to tangent line
    ncc=len(ccens)
    if ncc>=1:
        for ci in range(ncc):
            C=ccens[ci]
            for pi in range(0,npt,7):  # sample anchor points
                pt=P[:,pi]
                oncirc=(((pt-C)**2).sum(-1).sqrt()-crads[ci]).abs()<2e-4
                if float(oncirc.float().mean())<0.5:continue
                tg=tangent_at(pt,C)
                for m0 in range(0,npt,64):
                    m1=min(m0+64,npt)
                    pts2=P[:,m0:m1]
                    dist=(tg[...,0].unsqueeze(-1)*0+ tg[:,None,0]*pts2[...,0]+tg[:,None,1]*pts2[...,1]+tg[:,None,2]).abs()
                    ok=ok0[:,m0:m1]&oncirc.unsqueeze(-1)
                    sh=((dist<thresh)&ok).float().mean(0)
                    for h in torch.nonzero(sh>=minshare).flatten().tolist():
                        gm=m0+h
                        if gm==pi:continue
                        res.append(('tangpt',float(sh[h]),(names[pi],cnames[ci],names[gm])))
    # parallelism & perpendicularity among constructed+base lines
    nl=len(lins)
    if nl>=2:
        L2=torch.stack(lins,dim=1)
        lp=list(itertools.combinations(range(nl),2))
        random.shuffle(lp)
        lp=lp[:4000]
        for t0 in range(0,len(lp),1024):
            batch=lp[t0:t0+1024]
            ti=torch.tensor(batch,device=dev)
            l1=L2[:,ti[:,0]];l2=L2[:,ti[:,1]]
            cross=l1[...,0]*l2[...,1]-l1[...,1]*l2[...,0]
            dot=l1[...,0]*l2[...,0]+l1[...,1]*l2[...,1]
            finl=torch.isfinite(l1).all(-1)&torch.isfinite(l2).all(-1)
            shp=((cross.abs()<2e-5)&finl).float().mean(0)
            sho=((dot.abs()<2e-5)&finl).float().mean(0)
            for h in torch.nonzero(shp>=minshare).flatten().tolist():
                i,j=batch[h]
                res.append(('para',float(shp[h]),(lnames[i],lnames[j])))
            for h in torch.nonzero(sho>=minshare).flatten().tolist():
                i,j=batch[h]
                res.append(('perp',float(sho[h]),(lnames[i],lnames[j])))
    return res

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 4096
    nseeds=int(sys.argv[2]) if len(sys.argv)>2 else 30
    allres=[]
    for seed in range(nseeds):
        random.seed(seed*7919+3)
        pts,names,lins,lnames,ccens,crads,cnames,clean=run_batch(B,depth=20,seed=seed)
        res=scan(B,pts,names,lins,lnames,ccens,crads,cnames,clean)
        for r in res:allres.append((seed,)+r)
        print('seed',seed,'npts',len(pts),'hits',len(res),'time',round(time.time()-T0,1),flush=True)
    pickle.dump(allres,open('/tmp/gpu_deep_hits.pkl','wb'))
    # dedupe by name-signature across seeds: count frequencies
    from collections import Counter
    cnt=Counter()
    for r in allres:
        key=(r[1],tuple(sorted(r[3])))
        cnt[key]+=1
    print('--- repeated theorems (appear in multiple independent random programs = robust) ---')
    for k,c in cnt.most_common(40):
        if c>=2:print(c,k)
    print('total raw hits',len(allres),'unique sigs',len(cnt))
