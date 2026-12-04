# v4 harmonic scan: second-generation objects built from the Lemoine/symmedian structure
# harmonic quad ABCD: tangents at A,C meet on BD; symmedian point construction territory
import torch,time,itertools,os,pickle
torch.backends.cuda.matmul.allow_tf32=False
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_exhaustive.py')).read().split(chr(10)+'def main')[0])

def gen_harmonic_torch(n,seed=0):
    g=torch.Generator(device=dev).manual_seed(seed)
    # param: pick A,B,C on unit circle, solve D so that AB*CD=BC*DA
    tA=torch.zeros(n,device=dev)
    tB=torch.rand(n,device=dev,generator=g)*1.6+0.5
    tC=tB+torch.rand(n,device=dev,generator=g)*1.6+0.5
    # bisection on tD in (tC, tA+2pi)
    lo=tC+0.05;hi=tA+2*torch.pi-0.05
    for _ in range(80):
        mid=(lo+hi)/2
        def chord(t1,t2):return 2*torch.sin(torch.abs(t2-t1)/2)
        AB=chord(tA,tB);BC=chord(tB,tC);CD=chord(tC,mid);DA=chord(mid,tA+2*torch.pi)
        f=AB*CD-BC*DA
        pos=f>0
        lo=torch.where(pos,lo,mid);hi=torch.where(pos,mid,hi)
    tD=(lo+hi)/2
    ts=torch.stack([tA,tB,tC,tD],1)
    return torch.stack([torch.cos(ts),torch.sin(ts)],2)  # (n,4,2)

def tang(P,t1,t2):
    # tangent intersection at circle points indexed t1,t2 for unit circle points P[:,t1]
    pass

def build_h4_objects(P,L):
    # P: (B,4,2) unit circle. Returns dict name->(B,2) aligned arrays + lines
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    O=torch.zeros_like(A)
    obj={'A':A,'B':B,'C':C,'D':D,'O':O}
    # tangent intersection points: tang(XY) = meet of tangents at X,Y
    def tangint(U,V):
        # for unit circle: tangent at U: x.ux+y.uy=1. solve 2x2
        a1,b1=U[...,0],U[...,1];a2,b2=V[...,0],V[...,1]
        det=a1*b2-a2*b1
        det=torch.where(torch.abs(det)<1e-9,torch.sign(det)*1e-9+1e-9,det)
        x=(b2-b1)/det;y=(a1-a2)/det
        return torch.stack([x,y],-1)
    for x,y in itertools.combinations('ABCD',2):
        obj['tg'+x+y]=tangint(obj[x],obj[y])
    # depth-1 classics
    def midp(U,V):return (U+V)/2
    def inter2(P1,P2,P3,P4):
        d1=P2-P1;d2=P4-P3
        det=d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0]
        det=torch.where(torch.abs(det)<1e-9,torch.sign(det)*1e-9+1e-9,det)
        t=((P3-P1)[...,0]*d2[...,1]-(P3-P1)[...,1]*d2[...,0])/det
        return P1+t.unsqueeze(-1)*d1
    for x,y in itertools.combinations('ABCD',2):
        obj['mid'+x+y]=midp(obj[x],obj[y])
    obj['X']=inter2(A,C,B,D)  # diagonal intersection
    obj['Y']=inter2(A,B,C,D)
    obj['Z']=inter2(A,D,B,C)
    # LEMOINE-ADJACENT: scan objects = intersections of lines through tangent-points
    # symmedian point of the harmonic structure: K = intersection of lines tgAC-mid(AC) style hmm
    # practical: build all pairwise connectors among {tgXY} intersected with diagonals/sides
    tgs=['tgAB','tgAC','tgAD','tgBC','tgBD','tgCD']
    # symmedian-ish point: intersection of tgAC with midBD line etc
    for tx in tgs:
        for xy in ['AC','BD']:
            x,y=xy
            obj['xi('+tx+'.'+xy+')']=inter2(obj[tx],obj['mid'+xy] if 'mid'+xy in obj else obj[x],obj[x],obj[y]) if False else inter2(obj[tx],O,obj[x],obj[y])
    # reflections/projections of vertices on diagonals
    def proj(Pt,P1,P2):
        d=P2-P1
        t=((Pt-P1)*d).sum(-1)/(d*d).sum(-1).clamp_min(1e-12)
        return P1+t.unsqueeze(-1)*d
    for v in 'ABCD':
        for xy in ['AC','BD']:
            obj['pr'+v+xy]=proj(obj[v],obj[xy[0]],obj[xy[1]])
    # second intersections of median-ish lines with circle: sec of line through X and mid/opposite objects
    def sec(Pt,P1,P2):
        # line through P1,P2 intersect unit circle; return second intersection (first near Pt?) - both solutions then pick farther from Pt hmm
        d=P2-P1
        # solve |P1+t d|^2=1
        a=(d*d).sum(-1);b=2*(P1*d).sum(-1);c=(P1*P1).sum(-1)-1
        disc=(b*b-4*a*c).clamp_min(0)
        sq=torch.sqrt(disc)
        t1=(-b+sq)/(2*a).clamp_min(1e-12);t2=(-b-sq)/(2*a).clamp_min(1e-12)
        Q1=P1+t1.unsqueeze(-1)*d;Q2=P1+t2.unsqueeze(-1)*d
        d1=((Q1-Pt)**2).sum(-1);d2=((Q2-Pt)**2).sum(-1)
        return torch.where((d1<d2).unsqueeze(-1),Q2,Q1)
    # lines from vertices through tangent points -> second circle intersections (symmedian cevians!)
    for v in 'ABCD':
        for tx in tgs:
            obj['sec'+v+tx]=sec(obj[v],obj[v],obj[tx])
    # orthocenters/circumcenters of corner triangles with tangent points
    def ccen(p,q,r):
        ax,ay=p[...,0],p[...,1];bx,by=q[...,0],q[...,1];cx,cy=r[...,0],r[...,1]
        dd=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
        dd=torch.where(torch.abs(dd)<1e-9,torch.sign(dd)*1e-9+1e-9,dd)
        ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/dd
        uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/dd
        return torch.stack([ux,uy],-1)
    # circumcenters of vertex+tangentpoint triangles
    for v in 'ABCD':
        oth=[x for x in 'ABCD' if x!=v]
        for tx in tgs[:3]:
            obj['cc('+v+tx+')']=ccen(obj[v],obj[tx],obj[oth[0]])
    # arc midpoints: need angles — recover from positions on unit circle
    ang=torch.atan2(P[:,:,1],P[:,:,0])  # (B,4)
    tA,tB,tC,tD=ang[:,0],ang[:,1],ang[:,2],ang[:,3]
    def arcmidp(t1,t2):
        # midpoint of arc from t1 to t2 NOT containing others — use simple angular mean of minor arc
        d=(t2-t1)%(2*torch.pi)
        m=t1+d/2
        return torch.stack([torch.cos(m),torch.sin(m)],-1)
    for x,y in itertools.combinations('ABCD',2):
        xi='ABCD'.index(x);yi='ABCD'.index(y)
        obj['am'+x+y]=arcmidp(ang[:,xi],ang[:,yi])
    return obj


def scan_h7(n=2048,seed=0):
    P=gen_harmonic_torch(n,seed)
    obj=build_h4_objects(P,None)
    names=list(obj.keys())
    print('objects:',len(names))
    T=torch.stack([obj[k] for k in names],1)  # (B,nobj,2)
    B=T.shape[0]
    idx=torch.tensor([[[i,j,k] for i,j,k in itertools.combinations(range(len(names)),3)]],device=dev).squeeze(0)
    pts=T[:,idx.reshape(-1)]  # hmm memory — chunk it
    hits={}
    CH=2000
    for c0 in range(0,len(idx),CH):
        ii=idx[c0:c0+CH]
        p=T[:,ii.reshape(-1)].reshape(B,len(ii),3,2)
        ax,ay=p[:,:,0,0],p[:,:,0,1];bx,by=p[:,:,1,0],p[:,:,1,1];cx,cy=p[:,:,2,0],p[:,:,2,1]
        cr=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        scale=(torch.abs(bx-ax)+torch.abs(cy-ay)+torch.abs(by-ay)+torch.abs(cx-ax)).clamp_min(1e-9)
        frac=(torch.abs(cr)/scale<1e-7).float().mean(0)
        for m in torch.nonzero(frac>0.9).flatten().tolist():
            key=tuple(names[t] for t in ii[m].tolist())
            hits[key]=frac[m].item()
    print('triple hits:',len(hits))
    return hits,P,names

if __name__=='__main__':
    torch.manual_seed(0)
    hH,PH,nm=scan_h7(2048,0)
    # control: generic cyclic
    g=torch.Generator(device=dev).manual_seed(1)
    ts=torch.rand(2048,4,device=dev,generator=g)*5.5
    ts,_=torch.sort(ts,1)
    PG=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    obj=build_h4_objects(PG,None)
    names=list(obj.keys())
    T=torch.stack([obj[k] for k in names],1)
    B=T.shape[0]
    hitsG={}
    idx=torch.tensor(list(itertools.combinations(range(len(names)),3)),device=dev)
    CH=2000
    for c0 in range(0,len(idx),CH):
        ii=idx[c0:c0+CH]
        p=T[:,ii.reshape(-1)].reshape(B,len(ii),3,2)
        ax,ay=p[:,:,0,0],p[:,:,0,1];bx,by=p[:,:,1,0],p[:,:,1,1];cx,cy=p[:,:,2,0],p[:,:,2,1]
        cr=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        scale=(torch.abs(bx-ax)+torch.abs(cy-ay)+torch.abs(by-ay)+torch.abs(cx-ax)).clamp_min(1e-9)
        frac=(torch.abs(cr)/scale<1e-7).float().mean(0)
        for m in torch.nonzero(frac>0.9).flatten().tolist():
            key=tuple(names[t] for t in ii[m].tolist())
            hitsG[key]=frac[m].item()
    print('control hits:',len(hitsG))
    surv={k:v for k,v in hH.items() if hitsG.get(k,0)<0.3}
    print('HARMONIC-SPECIFIC SURVIVORS:',len(surv))
    for k,v in sorted(surv.items(),key=lambda x:-x[1])[:50]:
        print('%.2f/%.2f'%(v,hitsG.get(k,0)),k)
    pickle.dump({'harm':hH,'gen':hitsG,'names':nm},open('/tmp/h7scan.pkl','wb'))
    print('saved /tmp/h7scan.pkl')
