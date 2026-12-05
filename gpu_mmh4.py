# GPU-batched metric+angle constraint scan in harmonic cyclic quads
import torch, numpy as np, time, sys
dev='cuda'
torch.set_default_dtype(torch.float64)

def gen_harmonic_torch(seed,n,G_seed=0):
    # generate on CPU (cheap), return tensor (n,4,2)
    rng=np.random.RandomState(seed)
    out=[]
    tries=0
    while len(out)<n and tries<n*200:
        tries+=1
        arcs=np.sort(rng.rand(3)*4.2+0.6)
        tB=arcs[0];tC=arcs[0]+arcs[1]
        if tC>5.8: continue
        A=np.array([1.0,0.0]);B=np.array([np.cos(tB),np.sin(tB)]);C=np.array([np.cos(tC),np.sin(tC)])
        AB=np.linalg.norm(B-A);BC=np.linalg.norm(C-B)
        def f(t):
            D=np.array([np.cos(t),np.sin(t)])
            return AB*np.linalg.norm(D-C)-BC*np.linalg.norm(D-A)
        ts=np.linspace(tC+0.3,2*np.pi-0.3,300)
        vals=[f(t) for t in ts]
        sol=None
        for i in range(len(ts)-1):
            if vals[i]==0 or vals[i]*vals[i+1]<0:
                lo,hi=ts[i],ts[i+1]
                for _ in range(60):
                    mid=(lo+hi)/2
                    if f(lo)*f(mid)<=0: hi=mid
                    else: lo=mid
                sol=(lo+hi)/2
                break
        if sol is None: continue
        D=np.array([np.cos(sol),np.sin(sol)])
        out.append([A,B,C,D])
    return torch.tensor(np.array(out),device=dev)

def angat_t(U,V,W):
    d1=U-V;d2=W-V
    n=torch.sqrt((d1*d1).sum(-1))*torch.sqrt((d2*d2).sum(-1))
    c=(d1*d2).sum(-1)/n.clamp(min=1e-12)
    return torch.acos(c.clamp(-1,1))

def scan(batch_sys=256, nquad=6, nstarts=8, seed=0, timebox=1500, logf='gpu_mmh_hits.log'):
    torch.manual_seed(seed)
    quads=gen_harmonic_torch(seed+1000,nquad)  # (G,4,2)
    G=quads.shape[0]
    print('quads',G,flush=True)
    flog=open(logf,'a')
    t0=time.time();nsys=0;nhits=0
    while time.time()-t0<timebox:
        # sample system batch
        B=batch_sys
        def rsamp(k,exclude_none=True):
            return torch.randint(0,4,(B,),device=dev)
        # ensure distinctness loosely: accept collisions, they just weaken some systems
        v1=rsamp(1);v2=(v1+1+torch.randint(0,3,(B,),device=dev))%4
        fv=rsamp(1);o1=(fv+1+torch.randint(0,3,(B,),device=dev))%4
        o2=(fv+1+torch.randint(0,3,(B,),device=dev))%4
        u1=rsamp(1);u2=(u1+1+torch.randint(0,3,(B,),device=dev))%4
        # w pair disjoint from u pair: w1,w2 are the complement pair or cross — use complement pair permuted
        mask=torch.randint(0,2,(B,),device=dev)
        comp0=(6-(u1+1)-(u2+1))%4  # placeholder not exact; simpler: resample w and reject overlaps statistically by construction below
        w1=(u1+2+torch.randint(0,2,(B,),device=dev))%4
        w2=(u2+2+torch.randint(0,2,(B,),device=dev))%4
        # ensure w1!=w2 and disjoint-ish: when equal, flip w2
        eq=(w1==w2)
        w2=torch.where(eq,(w2+1)%4,w2)
        kind=torch.randint(0,2,(B,),device=dev)  # 0: rr-ish prod, 1: prod form — simplify: use prod form only + ratio form
        # run instances: expand to (B,G,S,2)
        X=torch.rand(B,G,nstarts,2,device=dev)*1.4-0.7
        qu=quads[None,:,None,:,:].expand(B,G,nstarts,4,2)
        # gather vertex coords: shape (B,G,S,2) per vertex index array
        def gv(idx):
            # idx (B,) -> pts (B,G,S,2)
            ii=idx.view(B,1,1,1,1).expand(B,G,nstarts,1,2)
            return torch.gather(qu,3,ii).squeeze(3)
        pv1,pv2,pfv,po1,po2,pu1,pu2,pw1,pw2=[gv(z) for z in (v1,v2,fv,o1,o2,u1,u2,w1,w2)]
        fixed=angat_t(po1,pfv,po2)
        def resid(X):
            a1=angat_t(pv1,X,pv2)-fixed
            du1=torch.sqrt(((X-pu1)**2).sum(-1))
            du2=torch.sqrt(((X-pu2)**2).sum(-1))
            dw1=torch.sqrt(((X-pw1)**2).sum(-1))
            dw2=torch.sqrt(((X-pw2)**2).sum(-1))
            # two metric forms mixed by kind mask
            a2_prod=du1*dw1-du2*dw2
            a2_rr=du1/du2.clamp(min=1e-9)-(dw1/dw2.clamp(min=1e-9))
            kk=kind.view(B,1,1).expand(B,G,nstarts)
            a2=torch.where(kk==0,a2_prod,a2_rr)
            return torch.stack([a1,a2],-1)  # (...,2)
        # Newton with numerical Jacobian
        h=1e-7
        for it in range(40):
            r=resid(X)
            e1=torch.zeros_like(X);e1[...,0]=h
            e2=torch.zeros_like(X);e2[...,1]=h
            J1=(resid(X+e1)-r)/h
            J2=(resid(X+e2)-r)/h
            # solve 2x2: J cols J1,J2
            a=J1[...,0];b=J2[...,0];c=J1[...,1];d=J2[...,1]
            det=a*d-b*c
            det=torch.where(det.abs()<1e-12,torch.full_like(det,1e-12),det)
            r0=r[...,0];r1v=r[...,1]
            dx=(d*r0-b*r1v)/det
            dy=(-c*r0+a*r1v)/det
            step=torch.stack([dx,dy],-1)
            nrm=torch.sqrt((step*step).sum(-1,keepdim=True))
            scale=torch.clamp(nrm/0.1,min=1.0)
            X=X-step/scale
        r=resid(X)
        conv=(r.abs().max(-1).values<1e-9)  # (B,G,S)
        # interior test: same-sign crosses
        interior=torch.ones(B,G,nstarts,dtype=torch.bool,device=dev)
        for i in range(4):
            aa=qu[...,i,:];bb=qu[...,(i+1)%4,:]
            cr=(bb[...,0]-aa[...,0])*(X[...,1]-aa[...,1])-(bb[...,1]-aa[...,1])*(X[...,0]-aa[...,0])
            interior &= (cr>1e-7)
        # flip: either all positive or all negative — compute both
        interior2=torch.ones(B,G,nstarts,dtype=torch.bool,device=dev)
        for i in range(4):
            aa=qu[...,i,:];bb=qu[...,(i+1)%4,:]
            cr=(bb[...,0]-aa[...,0])*(X[...,1]-aa[...,1])-(bb[...,1]-aa[...,1])*(X[...,0]-aa[...,0])
            interior2 &= (cr<-1e-7)
        interior=interior|interior2
        valid=conv&interior
        # cluster: round coords
        key=(X*1e5).round()/1e5
        # count distinct valid per (B,G): use unique per row — approximate: count distinct rounded keys among valid
        # do on CPU per system but vectorized-ish: move small data
        vvalid=valid
        nhits_batch=0
        xf=X*vvalid[...,None].float()
        cntvalid=vvalid.sum(-1).float().clamp(min=1)
        mean=(xf.sum(-2)/cntvalid[...,None])
        dev2=((X-mean[:,:,None,:])**2).sum(-1)
        dev2=torch.where(vvalid,dev2,torch.zeros_like(dev2))
        maxdev=dev2.max(-1).values
        novalid=vvalid.sum(-1)
        unique_ok=(novalid>0)&(maxdev<1e-8)
        nuniq=unique_ok.sum(-1)
        cand=nuniq>=2
        if cand.any():
            Xest=mean
            qb=quads[None,:,:,:].expand(B,G,4,2)
            ang=torch.atan2(qb[...,1],qb[...,0])
            def arcm(i,j):
                t1=ang[...,i];t2=ang[...,j]
                d=(t2-t1)%(2*np.pi)
                mid=t1+d/2
                return torch.stack([torch.cos(mid),torch.sin(mid)],-1)
            ams={'AB':arcm(0,1),'BC':arcm(1,2),'CD':arcm(2,3),'DA':arcm(3,0)}
            def lineX_t(P1,P2,P3,P4):
                d1=P2-P1;d2=P4-P3
                den=d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0]
                den=torch.where(den.abs()<1e-12,torch.full_like(den,1e-12),den)
                r=P3-P1
                t=(r[...,0]*d2[...,1]-r[...,1]*d2[...,0])/den
                return P1+t[...,None]*d1
            def coldev_t(A,Bb,C):
                d=Bb-A
                cr=d[...,0]*(C[...,1]-A[...,1])-d[...,1]*(C[...,0]-A[...,0])
                return cr.abs()/torch.sqrt((d*d).sum(-1)).clamp(min=1e-12)
            Qs={'ADBC':lineX_t(qb[...,0,:],qb[...,3,:],qb[...,1,:],qb[...,2,:]),
                'ABCD':lineX_t(qb[...,0,:],qb[...,1,:],qb[...,2,:],qb[...,3,:]),
                'diag':lineX_t(qb[...,0,:],qb[...,2,:],qb[...,1,:],qb[...,3,:])}
            hitmask=torch.zeros(B,dtype=torch.bool,device=dev)
            hitdesc=[]
            for amn,amp in ams.items():
                for qn,q in Qs.items():
                    devv=coldev_t(amp,q,Xest)
                    ex=(devv<1e-8)&unique_ok
                    nhit=ex.sum(-1)
                    thishit=(nhit>=2)&(nhit==nuniq)
                    hitmask|=thishit
                    if thishit.any():
                        for bi in torch.nonzero(thishit).flatten().cpu().numpy():
                            hitdesc.append((bi,amn+':'+qn,qn))
            # concyc: X, arcmid, vertex pair concyclic <=> equal power test via circle through v1,v2,X and distance to am
            def circum_t(P1,P2,P3):
                # solve perp bisector intersection, vectorized 2x2
                m1=(P1+P2)/2;m2=(P1+P3)/2
                d1=P2-P1;d2=P3-P1
                a=d1[...,0];b=d1[...,1];c=d2[...,0];d=d2[...,1]
                e1=(m1* d1).sum(-1);e2=(m2*d2).sum(-1)
                det=a*d-b*c
                det=torch.where(det.abs()<1e-12,torch.full_like(det,1e-12),det)
                cx=(e1*d-b*e2)/det
                cy=(a*e2-e1*c)/det
                return torch.stack([cx,cy],-1)
            # perp/parallel conclusions: line X-arcmid perp/parallel to sides/diags; line XQ perp sides
            def angdev_perp(P1,P2,P3,P4):
                d1=P2-P1;d2=P4-P3
                cr=(d1*d2).sum(-1)
                return cr.abs()/(torch.sqrt((d1*d1).sum(-1))*torch.sqrt((d2*d2).sum(-1))).clamp(min=1e-12)
            sidepairs=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
            for amn,amp in ams.items():
                for s1,s2 in sidepairs:
                    pv=angdev_perp(Xest,amp,qb[...,s1,:],qb[...,s2,:])
                    ex=(pv<1e-8)&unique_ok
                    nhit=ex.sum(-1)
                    thishit=(nhit>=2)&(nhit==nuniq)
                    hitmask|=thishit
                    if thishit.any():
                        for bi in torch.nonzero(thishit).flatten().cpu().numpy():
                            hitdesc.append((bi,'perp:%s-%d%d'%(amn,s1,s2),amn))
            import itertools as IT
            for v1i,v2i in IT.combinations(range(4),2):
                cc=circum_t(qb[...,v1i,:],qb[...,v2i,:],Xest)
                rr=torch.sqrt(((qb[...,v1i,:]-cc)**2).sum(-1))
                for amn,amp in ams.items():
                    dcv=(torch.sqrt(((amp-cc)**2).sum(-1))-rr).abs()
                    ex=(dcv<1e-8)&unique_ok
                    nhit=ex.sum(-1)
                    thishit=(nhit>=2)&(nhit==nuniq)
                    hitmask|=thishit
                    if thishit.any():
                        for bi in torch.nonzero(thishit).flatten().cpu().numpy():
                            hitdesc.append((bi,'concyc%d%d:%s'%(v1i,v2i,amn),amn))
            for bi,amn,qn in hitdesc:
                nhits_batch+=1
                flog.write('GPUHIT v1v2=%d,%d fix=%d,%d,%d u=%d,%d w=%d,%d kind=%d concl=%s,%s\n'%(v1[bi],v2[bi],fv[bi],o1[bi],o2[bi],u1[bi],u2[bi],w1[bi],w2[bi],kind[bi],amn,qn))
                flog.flush()
                print('GPUHIT',amn,qn,flush=True)
        nsys+=B
        nhits+=nhits_batch
        if (nsys//B)%4==0:
            print('gpu progress',nsys,nhits,'%.0fs'%(time.time()-t0),flush=True)
    print('GPUDONE',nsys,nhits,flush=True)

if __name__=='__main__':
    scan(seed=int(sys.argv[1]) if len(sys.argv)>1 else 0,logf='gpu_mmh4_hits.log')
