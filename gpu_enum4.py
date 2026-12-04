"""Depth-3 expanded: tangent-quadrilateral objects + tangent-concurrency scanning."""
import torch,itertools,time,sys,pickle
import numpy as np
dev='cuda'
exec(open('/tmp/gpu_enum2.py').read().split("if __name__")[0])

def tangent_at(pt,cen):
    d=pt-cen
    a,b=d[...,0],d[...,1]
    c=-(a*pt[...,0]+b*pt[...,1])
    n=(a*a+b*b).sqrt().clamp_min(1e-9)
    return torch.stack([a/n,b/n,c/n],dim=-1)

def build_depth3(P,L):
    P2,names,anc=build_depth2(P,L)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    # tangent lines at the 4 vertices to unit circle: tangent at point p on unit circle is x.p=1
    vt=[]
    for i in range(4):
        pi=P[:,i]
        # line: pi.x = 1 -> a=pi0,b=pi1,c=-1
        vt.append(torch.stack([pi[...,0],pi[...,1],-torch.ones_like(pi[...,0])],dim=-1))
    # tangent intersections for pairs
    pairs=[(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(3,0,'DA'),(0,2,'AC'),(1,3,'BD')]
    for i,j,nm in pairs:
        ti=inter_ll(vt[i],vt[j])
        add(ti,'tangint'+nm,(1<<i)|(1<<j))
    # second intersections of lines joining tangent intersections with opposite vertices — skip for now
    P3=torch.stack(objs,dim=1)
    return P3,names,anc

if __name__=='__main__':
    T0=time.time()
    B=int(sys.argv[1]) if len(sys.argv)>1 else 4096
    torch.manual_seed(0)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    P=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
    P3,names,anc=build_depth3(P,L)
    N=len(names)
    print('objects:',N,flush=True)
    anc_t=torch.tensor(anc,device=dev)
    finite=torch.isfinite(P3).all(-1)
    core=[]
    for i,nm in enumerate(names):
        if len(nm)==1 or nm.startswith(('mid(','ortho(','incen(','centr(','inter(','arcmid','tangint')):
            core.append(i)
    print('core:',len(core),flush=True)
    trip=list(itertools.combinations(core,3))
    print('triples:',len(trip),flush=True)
    results=[]
    thresh=4e-5;minshare=0.9
    chunk=256
    tidx=torch.tensor(trip,device=dev)
    # SCAN 1: tangent incidence with objects (as before)
    for s in range(0,len(trip),chunk):
        idx=tidx[s:s+chunk]
        pa=P3[:,idx[:,0]];pb=P3[:,idx[:,1]];pc=P3[:,idx[:,2]]
        cen,rad=circ3(pa,pb,pc)
        onu=(((pa*pa).sum(-1)-1).abs()<1e-4)&(((pb*pb).sum(-1)-1).abs()<1e-4)&(((pc*pc).sum(-1)-1).abs()<1e-4)
        valid=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]&(rad>1e-4)&(rad<50)&(~onu)
        for anchor in range(3):
            ppt=[pa,pb,pc][anchor]
            tang=tangent_at(ppt,cen)
            for m0 in range(0,N,64):
                m1=min(m0+64,N)
                pts=P3[:,m0:m1]
                lv=tang.unsqueeze(2);xv=pts.unsqueeze(1)
                dist=(lv[...,0]*xv[...,0]+lv[...,1]*xv[...,1]+lv[...,2]).abs()
                finm=torch.isfinite(pts).all(-1).unsqueeze(1)&valid.unsqueeze(-1)
                ok=(dist<thresh)&finm
                shares=ok.float().mean(0)
                hits=torch.nonzero(shares>=minshare)
                for h in hits.tolist():
                    ti,mi=h
                    globm=m0+mi
                    if globm in [int(x) for x in idx[ti]]:continue
                    u=int(anc_t[idx[ti,0]]|anc_t[idx[ti,1]]|anc_t[idx[ti,2]]|anc_t[globm])
                    if (u&15)!=15:continue
                    results.append(('tang',float(shares[ti,mi]),
                        (names[int(idx[ti,anchor])],names[int(idx[ti,(anchor+1)%3])],names[int(idx[ti,(anchor+2)%3])],names[globm])))
        if s%(chunk*40)==0:print('progress',s,'hits',len(results),'time',time.time()-T0,flush=True)
    print('scan1 done hits',len(results),'time',time.time()-T0,flush=True)
    # SCAN 2: tangent concurrency with pairs of the 6 base lines (sides/diagonals)
    # for each circle triple+anchor: does tangent line meet line Lp on line Lq? equivalently are tang,lp,lq concurrent
    lpairs=[(0,1,'AB'),(1,2,'BC'),(2,3,'CD'),(3,0,'DA'),(0,2,'AC'),(1,3,'BD')]
    lnames=['AB','BC','CD','DA','AC','BD']
    res2=[]
    linepairs=list(itertools.combinations(range(6),2))
    for s in range(0,len(trip),chunk):
        idx=tidx[s:s+chunk]
        pa=P3[:,idx[:,0]];pb=P3[:,idx[:,1]];pc=P3[:,idx[:,2]]
        cen,rad=circ3(pa,pb,pc)
        onu=(((pa*pa).sum(-1)-1).abs()<1e-4)&(((pb*pb).sum(-1)-1).abs()<1e-4)&(((pc*pc).sum(-1)-1).abs()<1e-4)
        valid=finite[:,idx[:,0]]&finite[:,idx[:,1]]&finite[:,idx[:,2]]&(rad>1e-4)&(rad<50)&(~onu)
        for anchor in range(3):
            ppt=[pa,pb,pc][anchor]
            tang=tangent_at(ppt,cen)  # (B,c,3)
            for (li,lj) in linepairs:
                l1=L[:,li];l2=L[:,lj]  # (B,3)
                # concurrency determinant of 3 lines: det of stacked matrix
                # det [[t0,t1,t2],[l1],[l2]]
                t0,t1,t2=tang[...,0],tang[...,1],tang[...,2]
                a1,b1,c1=l1[:,0].unsqueeze(1),l1[:,1].unsqueeze(1),l1[:,2].unsqueeze(1)
                a2,b2,c2=l2[:,0].unsqueeze(1),l2[:,1].unsqueeze(1),l2[:,2].unsqueeze(1)
                det=t0*(b1*c2-b2*c1)-t1*(a1*c2-a2*c1)+t2*(a1*b2-a2*b1)
                # scale normalize
                scale=(t0*t0+t1*t1).sqrt().clamp_min(1e-9)
                val=det.abs()/scale
                inc1=(l1[:,0].unsqueeze(1)*ppt[...,0]+l1[:,1].unsqueeze(1)*ppt[...,1]+l1[:,2].unsqueeze(1)).abs()<1e-4
                inc2=(l2[:,0].unsqueeze(1)*ppt[...,0]+l2[:,1].unsqueeze(1)*ppt[...,1]+l2[:,2].unsqueeze(1)).abs()<1e-4
                ok=(val<thresh)&valid&(finite[:,idx[:,anchor]])&(~inc1)&(~inc2)
                shares=ok.float().mean(0)
                hiti=torch.nonzero(shares>=minshare).flatten().tolist()
                for ti in hiti:
                    results.append(('tangconc',float(shares[ti]),
                        (names[int(idx[ti,anchor])],names[int(idx[ti,(anchor+1)%3])],names[int(idx[ti,(anchor+2)%3])],lnames[li],lnames[lj])))
    print('scan2 done total hits',len(results),'time',time.time()-T0,flush=True)
    pickle.dump({'res':results,'names':names},open('/tmp/gpu_enum4_hits.pkl','wb'))
    seen=set()
    for r in sorted(results,key=lambda x:-x[1])[:120]:
        key=r[2]
        if key in seen:continue
        seen.add(key)
        if r[0]=='tang':
            print('%.2f tang@%s circ(%s,%s,%s) thru %s'%(r[1],r[2][0],r[2][0],r[2][1],r[2][2],r[2][3]))
        else:
            print('%.2f tang@%s circ(%s,%s,%s) conc with lines %s,%s'%(r[1],r[2][0],r[2][0],r[2][1],r[2][2],r[2][3],r[2][4]))
