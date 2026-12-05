# iff-scan: correlate incidence deviations across many random cyclic quads
# hypothesis: if dev_A small implies dev_B small across instances, "A iff B" candidate problem
import torch, numpy as np, time, sys
dev='cuda'
torch.set_default_dtype(torch.float64)

def lineX_t(P1,P2,P3,P4):
    d1=P2-P1;d2=P4-P3
    den=d1[...,0]*d2[...,1]-d1[...,1]*d2[...,0]
    den=torch.where(den.abs()<1e-12,torch.full_like(den,1e-12),den)
    r=P3-P1
    t=(r[...,0]*d2[...,1]-r[...,1]*d2[...,0])/den
    return P1+t[...,None]*d1

def circum_t(P1,P2,P3):
    m1=(P1+P2)/2;m2=(P1+P3)/2
    d1=P2-P1;d2=P3-P1
    a=d1[...,0];b=d1[...,1];c=d2[...,0];d=d2[...,1]
    e1=(m1*d1).sum(-1);e2=(m2*d2).sum(-1)
    det=a*d-b*c
    det=torch.where(det.abs()<1e-12,torch.full_like(det,1e-12),det)
    cx=(e1*d-b*e2)/det
    cy=(a*e2-e1*c)/det
    return torch.stack([cx,cy],-1)

def gen_batch(n,seed):
    rng=np.random.RandomState(seed)
    out=[]
    while len(out)<n:
        m=min(n*2,4096)
        arcs=np.sort(rng.rand(m,3)*3.6+0.7,axis=1)
        a4=2*np.pi-arcs.sum(1)
        good=a4>0.5
        arcs=arcs[good];a4=a4[good]
        for i in range(len(arcs)):
            th=np.concatenate([[0],np.cumsum(np.concatenate([arcs[i],[a4[i]]]))])[:-1]
            pts=np.stack([np.cos(th),np.sin(th)],-1)
            dd=min(np.linalg.norm(pts[j]-pts[(j+1)%4]) for j in range(4))
            if dd<0.5: continue
            out.append(pts)
            if len(out)>=n: break
    return torch.tensor(np.array(out[:n]),device=dev)

def compute_devs(q):
    # q: (N,4,2) cyclic quads on unit circle. returns dict name -> (N,) deviation
    A,B,C,D=q[:,0],q[:,1],q[:,2],q[:,3]
    devs={}
    # metric relations on sides
    def ln(P1,P2): return torch.sqrt(((P1-P2)**2).sum(-1))
    AB,BC,CD,DA=ln(A,B),ln(B,C),ln(C,D),ln(D,A)
    AC,BD=ln(A,C),ln(B,D)
    devs['harmonic']=(AB*CD-BC*DA).abs()/(AB*CD+1e-9)
    devs['bicentric-ish']=(AB+CD-BC-DA).abs()
    devs['perpdiag']=torch.abs(((C-A)*(D-B)).sum(-1))/(AC*BD)
    devs['eqdiag']=(AC-BD).abs()
    # angle relations: cos-based deviations
    def cosat(U,V,W):
        d1=U-V;d2=W-V
        return (d1*d2).sum(-1)/torch.sqrt((d1*d1).sum(-1)*(d2*d2).sum(-1)).clamp(min=1e-12)
    # angle B = angle A + angle C style — use directed-ish proxies via cos of differences is hard; use tan half? simplify: compare angles via cos
    cosA=cosat(D,A,B);cosB=cosat(A,B,C);cosC=cosat(B,C,D);cosD=cosat(C,D,A)
    devs['B=2A-ish']=(cosB-(2*cosA**2-1)).abs()
    # isosceles trapezoid
    devs['isotrap']=(ln(A,D)-ln(B,C)).abs()+torch.abs(((D-A)*(C-B)).sum(-1))/(DA*BC+1e-9)*0
    # constructions
    P=lineX_t(A,B,C,D)
    Q=lineX_t(A,D,B,C)
    R=lineX_t(A,C,B,D)
    E=(A+B)/2;F=(C+D)/2  # midpoints AB,CD
    S=lineX_t(E,F,A,D)
    T=lineX_t(E,F,B,C)
    # tangency deviation of circles PEF, QST
    c1=circum_t(P,E,F);r1=torch.sqrt(((P-c1)**2).sum(-1))
    c2=circum_t(Q,S,T);r2=torch.sqrt(((Q-c2)**2).sum(-1))
    dd=torch.sqrt(((c1-c2)**2).sum(-1))
    # orthocenter-ish: O on line? Gauss line: midpoints of diagonals+RQ collinear — always true, skip
    # Simson: foot deviations skip
    # angle bisector concurrence: bisectors of angle B and D meet on AC?
    # tangents at opposite vertices meet on diagonal (harmonic signature)
    # tangent at A: perp to OA (O=origin). intersection of tangents at A and C:
    def tangent_isect(V1,V2):
        # tangent at V (unit circle): x·V=1. solve for both
        # solve [V1;V2] x = [1,1]
        a,b=V1[:,0],V1[:,1];c,d=V2[:,0],V2[:,1]
        det=a*d-b*c
        det=torch.where(det.abs()<1e-12,torch.full_like(det,1e-12),det)
        x=(d-c)/det*0+ (d*1-b*1)/det
        y=(a*1-c*1)/det*0+ (a-c)*0
        # proper 2x2 solve: x=(1*d - 1*b)/det ; y=(a*1 - c*1)/det
        x=(d-b)/det
        y=(a-c)/det
        return torch.stack([x,y],-1)
    Tac=tangent_isect(A,C)
    dBD=D-B
    devs['tangAC-on-BD']=torch.abs(dBD[:,0]*(Tac[:,1]-B[:,1])-dBD[:,1]*(Tac[:,0]-B[:,0]))/torch.sqrt((dBD*dBD).sum(-1)).clamp(min=1e-9)
    Tbd=tangent_isect(B,D)
    dAC=C-A
    devs['tangBD-on-AC']=torch.abs(dAC[:,0]*(Tbd[:,1]-A[:,1])-dAC[:,1]*(Tbd[:,0]-A[:,0]))/torch.sqrt((dAC*dAC).sum(-1)).clamp(min=1e-9)
    # brocard existence: angle ABX=BCX=CDX=DAX solvability proxy — use known iff harmonic: devs capture via tangent test already
    # incircle: sums equal AND angle bisectors concurrent — bicentric-ish covers part; add bisector concurrence:
    # internal bisector at A direction: unit vectors along AB,AD
    def bisect_dir(V,U1,U2):
        d1=U1-V;d2=U2-V
        d1=d1/torch.sqrt((d1*d1).sum(-1,keepdim=True)).clamp(min=1e-12)
        d2=d2/torch.sqrt((d2*d2).sum(-1,keepdim=True)).clamp(min=1e-12)
        return d1+d2
    ba=bisect_dir(A,B,D);bc=bisect_dir(C,B,D)
    # bisectors at A and C meet at incenter candidate; test on bisector at B
    ia=lineX_t(A,A+ba,C,C+bc)
    bb_=bisect_dir(B,A,C)
    dbb=bb_
    devs['bisect-conc']=torch.abs(dbb[:,0]*(ia[:,1]-B[:,1])-dbb[:,1]*(ia[:,0]-B[:,0]))/torch.sqrt((dbb*dbb).sum(-1)).clamp(min=1e-9)
    # arc midpoint of CD on line with diagonal intersection R and midpoint of AB?
    ang=torch.atan2(q[:,:,1],q[:,:,0])
    t1=ang[:,2];t2=ang[:,3]
    dd2=(t2-t1)%(2*np.pi)
    mid=t1+dd2/2
    Mc=torch.stack([torch.cos(mid),torch.sin(mid)],-1)
    Eab=(A+B)/2
    dmm=Mc-Eab
    devs['arcmidCD-REab']=torch.abs(dmm[:,0]*(R[:,1]-Eab[:,1])-dmm[:,1]*(R[:,0]-Eab[:,0]))/torch.sqrt((dmm*dmm).sum(-1)).clamp(min=1e-9)
    # Miquel point U = inverse of R in unit circle
    Rn2=(R*R).sum(-1,keepdim=True).clamp(min=1e-9)
    U=R/Rn2
    # U coincidences: U on diagonal AC? on BD? U midpoint relations
    devs['U-on-AC']=torch.abs(dAC[:,0]*(U[:,1]-A[:,1])-dAC[:,1]*(U[:,0]-A[:,0]))/torch.sqrt((dAC*dAC).sum(-1)).clamp(min=1e-9)
    # U on line through midpoints of AB,CD (Newton-ish)
    Eab2=(A+B)/2;Fcd=(C+D)/2
    dEF=Fcd-Eab2
    devs['U-on-EFmid']=torch.abs(dEF[:,0]*(U[:,1]-Eab2[:,1])-dEF[:,1]*(U[:,0]-Eab2[:,0]))/torch.sqrt((dEF*dEF).sum(-1)).clamp(min=1e-9)
    # P=ABxCD coincides structures: PR perpendicular PQ? (O orthocenter of PQR always true skip)
    # orthocenter of triangle PQR is O always (Brocard) — instead: R equidistant cond
    devs['RA=RC']=(ln(R,A)-ln(R,C)).abs()
    devs['RB=RD']=(ln(R,B)-ln(R,D)).abs()
    # spiral center U: ratio UA/UB equals AC-ish?
    devs['UA=UD']=(ln(U,A)-ln(U,D)).abs()
    devs['UB=UC']=(ln(U,B)-ln(U,C)).abs()
    # symmedian: tangent at B meets line AC on... tangent intersection Tac with B collinear with R?
    devs['TacB-R']=torch.abs((B-Tac)[:,0]*(R[:,1]-Tac[:,1])-(B-Tac)[:,1]*(R[:,0]-Tac[:,0]))/torch.sqrt(((B-Tac)*(B-Tac)).sum(-1)).clamp(min=1e-9)
    # midpoint of PQ on diagonal?
    mpq=(P+Q)/2
    devs['midPQ-on-AC']=torch.abs(dAC[:,0]*(mpq[:,1]-A[:,1])-dAC[:,1]*(mpq[:,0]-A[:,0]))/torch.sqrt((dAC*dAC).sum(-1)).clamp(min=1e-9)
    devs['midPQ-on-BD']=torch.abs(dBD[:,0]*(mpq[:,1]-B[:,1])-dBD[:,1]*(mpq[:,0]-B[:,0]))/torch.sqrt((dBD*dBD).sum(-1)).clamp(min=1e-9)
    # Ptolemy equality-ish: AC*BD vs AB*CD+BC*DA always equal for cyclic! skip
    # AB*BC = CD*DA type multiplicative relations
    devs['prod-adj']=(AB*BC-CD*DA).abs()/(AB*BC+1e-9)
    devs['prod-ab-bd']=(AB*BD-CD*AC).abs()/(AB*BD+1e-9)
    # angle relations measured properly: angle DAB vs BCD supplementary always; use half-angles: angle ADB = 2 angle ABD?
    def angat_t2(U,V,W):
        d1=U-V;d2=W-V
        return torch.acos(((d1*d2).sum(-1)/torch.sqrt((d1*d1).sum(-1)*(d2*d2).sum(-1)).clamp(min=1e-12)).clamp(-1,1))
    aADB=angat_t2(A,D,B);aABD=angat_t2(A,B,D)
    devs['ADB=2ABD']=(aADB-2*aABD).abs()
    devs['ADB=ABD+pi/3-ish']=(aADB-aABD-np.pi/3).abs()
    aBAC=angat_t2(B,A,C);aDAC=angat_t2(D,A,C)
    devs['ACbisectA']=(aBAC-aDAC).abs()
    aBCA=angat_t2(B,C,A);aDCA=angat_t2(D,C,A)
    devs['ACbisectC']=(aBCA-aDCA).abs()
    devs['ACbisectAC']=(aBAC-aDCA).abs()+(aBCA-aDCA).abs()*0
    # two-level constructed deviations
    # tangent at D meets BA,BC (2021G4 objects): E_t, F_t; deviation TE||CD-type coincidences
    # simpler: intersections of tangents at adjacent vertices
    Tab=tangent_isect(A,B);Tcd=tangent_isect(C,D)
    devs['Tab-on-CD']=torch.abs(dBD[:,0]*(Tab[:,1]-B[:,1])-dBD[:,1]*(Tab[:,0]-B[:,0]))/torch.sqrt((dBD*dBD).sum(-1)).clamp(min=1e-9)*0
    # Tab Tcd line through R?
    dtt=Tcd-Tab
    devs['TabTcd-thru-R']=torch.abs(dtt[:,0]*(R[:,1]-Tab[:,1])-dtt[:,1]*(R[:,0]-Tab[:,0]))/torch.sqrt((dtt*dtt).sum(-1)).clamp(min=1e-9)
    # line TabTcd parallel BD?
    devs['TabTcd-par-BD']=torch.abs(dtt[:,0]*dBD[:,1]-dtt[:,1]*dBD[:,0])/torch.sqrt((dtt*dtt).sum(-1)*(dBD*dBD).sum(-1)).clamp(min=1e-9)
    # intersection X1 of line-through-midpoints: Gauss line passes through midpoint of PQ? (Newton for cyclic?)
    mad=(A+C)/2;mbd=(B+D)/2  # diagonal midpoints
    dgl=mbd-mad
    devs['gauss-thru-midPQ']=torch.abs(dgl[:,0]*(mpq[:,1]-mad[:,1])-dgl[:,1]*(mpq[:,0]-mad[:,0]))/torch.sqrt((dgl*dgl).sum(-1)).clamp(min=1e-9)
    # U (miquel) on gauss line?
    devs['U-on-gauss']=torch.abs(dgl[:,0]*(U[:,1]-mad[:,1])-dgl[:,1]*(U[:,0]-mad[:,0]))/torch.sqrt((dgl*dgl).sum(-1)).clamp(min=1e-9)
    # circles with diameters AC,BD coaxial always (Gauss-Bodenmiller) skip
    # foot of O on PQ: coincides with U? (known true for cyclic — skip, theorem)
    # angle bisectors of angle P and angle Q perpendicular?
    # ratio R divides AC: RA*RC power-ish equal RB*RD always (intersecting chords - theorem skip)
    # incircle of triangles: skip
    # EQ type: AB/CD = tangent lengths ratio?
    # fresh: line joining midpoints of arcs AB,CD passes through R?
    def arcmidt(i,j):
        t1=ang[:,i];t2=ang[:,j]
        d=(t2-t1)%(2*np.pi)
        m=t1+d/2
        return torch.stack([torch.cos(m),torch.sin(m)],-1)
    Mab=arcmidt(0,1);Mcd=arcmidt(2,3);Mbc=arcmidt(1,2);Mad=arcmidt(3,0)
    dmcm=Mcd-Mab
    devs['arcmidAC-thru-R']=torch.abs(dmcm[:,0]*(R[:,1]-Mab[:,1])-dmcm[:,1]*(R[:,0]-Mab[:,0]))/torch.sqrt((dmcm*dmcm).sum(-1)).clamp(min=1e-9)
    dmcb=Mad-Mbc
    devs['arcmidBD-thru-R']=torch.abs(dmcb[:,0]*(R[:,1]-Mbc[:,1])-dmcb[:,1]*(R[:,0]-Mbc[:,0]))/torch.sqrt((dmcb*dmcb).sum(-1)).clamp(min=1e-9)
    # arcmid line MabMcd perpendicular EF midpoint line?
    # P coincides with tangent intersection Tbd? P on tangent at B?
    devs['P-on-tangB']=torch.abs((P*B).sum(-1)-1).abs()  # tangent at B: x·B=1
    devs['Q-on-tangA']=torch.abs((Q*A).sum(-1)-1).abs()
    devs['Q-on-tangD']=torch.abs((Q*D).sum(-1)-1).abs()
    # spiral similarity ratio: AB/CD equals BC/DA (harmonic again diff form)
    devs['harm-alt']=(AB*DA-BC*CD).abs()/(AB*DA+1e-9)
    return devs

def gen_batch_nc(n,seed):
    rng=np.random.RandomState(seed)
    out=[]
    while len(out)<n:
        pts=rng.rand(40,4,2)*2-1
        for p in pts:
            cx=p.mean(0)
            ang=np.arctan2(p[:,1]-cx[1],p[:,0]-cx[0])
            order=np.argsort(ang)
            q=p[order]
            ok=True
            for i in range(4):
                a=q[i];b=q[(i+1)%4];c=q[(i+2)%4]
                if np.cross(b-a,c-b)<0.08: ok=False;break
            if ok:
                out.append(q)
                if len(out)>=n: break
    return torch.tensor(np.array(out[:n]),device=dev)

def scan(seed=0,total=200000,timebox=3000):
    t0=time.time()
    alldev={}
    n=0
    while n<total and time.time()-t0<timebox:
        q=gen_batch_nc(2048,seed+n)
        d=compute_devs(q)
        for k,v in d.items():
            if k.startswith('tang') or k.startswith('Tac') or k.startswith('Tab') or k in ('P-on-tangB','Q-on-tangA','Q-on-tangD'): continue
            alldev.setdefault(k,[]).append(v.cpu())
        n+=len(q)
    print('scanned',n,'quads')
    dd={k:torch.cat(v) for k,v in alldev.items()}
    names=list(dd)
    print('pairwise implication scan (smallness correlation):')
    # for each ordered pair (a,b): take quads with smallest 1% dev_a; compare mean dev_b vs baseline
    res=[]
    for a in names:
        da=dd[a]
        thresh=torch.quantile(da,0.01)
        sel=da<=thresh
        for b in names:
            if a==b: continue
            db=dd[b]
            ratio=(db[sel].mean()/db.mean()).item()
            res.append((ratio,a,b))
    res.sort()
    for ratio,a,b in res[:15]:
        print('%.3f  %s small => %s small'%(ratio,a,b))

if __name__=='__main__':
    scan(seed=int(sys.argv[1]) if len(sys.argv)>1 else 0)
