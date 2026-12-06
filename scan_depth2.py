"""Depth-2 cross-world scan: couple incenters with orthocenters/diagonal/Miquel world.
Aligned fp64 CPU batch scan (GPU fp32 noise floor killed deep random; aligned fp64 CPU is exact).
Objects:
 depth-1: seeds A-D, E=AB.CD F=AD.BC P=AC.BD, O, incenters IA..ID (face), orthocenters HA..HD, mids, Q (Miquel)
 depth-2: intersections of cross lines line(incX, orthY) with the 6 side/diagonal lines and with each other (selective)
Scan: collinear triples + concyclic quadruples among cross-world objects, exact fp64, across many cyclic quads (aligned).
"""
import numpy as np, itertools, sys, pickle, time

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return np.array([ux,uy])
def ortho(A,B,C):
    cc=ccen(A,B,C)
    return None if cc is None else A+B+C-2*cc
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(d)<1e-13: return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return np.array([px,py])
def invInCircle(P,O,r=1.0):
    d2=(P-O)@(P-O)
    if d2<1e-13: return None
    return O+(P-O)*r*r/d2

def build(A,B,C,D):
    V={}
    V['A'],V['B'],V['C'],V['D']=A,B,C,D
    V['O']=np.array([0.0,0.0])
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);P=lineX(A,C,B,D)
    V['E'],V['F'],V['P']=E,F,P
    if P is not None: V['Q']=invInCircle(P,V['O'])
    else: V['Q']=None
    tris={'a':('B','C','D'),'b':('A','C','D'),'c':('A','B','D'),'d':('A','B','C')}
    # IA = incenter of BCD (opp A) etc, HA orthocenter of BCD
    for k,(x,y,z) in tris.items():
        V['I'+k]=incenter(V[x],V[y],V[z])
        V['H'+k]=ortho(V[x],V[y],V[z])
    return V

def randquads(rng,n):
    out=[]
    while len(out)<n:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        out.append([np.array([np.cos(a),np.sin(a)]) for a in angs])
    return out

def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-12: return 0.0
    return abs(v1[0]*v2[1]-v1[1]*v2[0])/nv
def circdev(a,b,c,dd):
    cc=ccen(a,b,c)
    if cc is None: return 999.
    r=np.linalg.norm(a-cc)
    return abs(np.linalg.norm(dd-cc)-r)

def main():
    NQUAD=int(sys.argv[1]) if len(sys.argv)>1 else 60
    rng=np.random.RandomState(1)
    quads=randquads(rng,NQUAD)
    Vs=[]
    for q in quads:
        V=build(*q)
        # depth-2: cross lines incX-orthY intersected with sides/diags + E,F lines
        base=['A','B','C','D','E','F','P','Q','O','Ia','Ib','Ic','Id','Ha','Hb','Hc','Hd']
        # lines sides/diags as point pairs
        sidepairs=[('A','B'),('B','C'),('C','D'),('D','A'),('A','C'),('B','D')]
        d2={}
        for ik in ['Ia','Ib','Ic','Id']:
            for hk in ['Ha','Hb','Hc','Hd']:
                for si,(x,y) in enumerate(sidepairs):
                    nm='%s%s_s%d'%(ik,hk,si)
                    if V.get(ik) is None or V.get(hk) is None: continue
                    pt=lineX(V[ik],V[hk],V[x],V[y])
                    d2[nm]=pt
        # also intersections of cross-lines with each other (same incenter, diff ortho etc) -- skip for now
        Vs.append((V,d2))
    # collect keys present in all
    keys2=[k for k in Vs[0][1] if all(k in v[1] and v[1][k] is not None for v in Vs)]
    base=['A','B','C','D','E','F','P','Q','O','Ia','Ib','Ic','Id','Ha','Hb','Hc','Hd']
    baseok=[k for k in base if all(Vs[0][0].get(k) is not None for _ in [1])]
    print('depth2 objects aligned:',len(keys2),'base:',len(baseok))
    # scan concyc: quadruples with >=1 incenter and >=1 ortho/diag-world object (cross-world filter)
    incs=['Ia','Ib','Ic','Id']
    orthoworld=['Ha','Hb','Hc','Hd','E','F','P','Q','O']
    allobjs=baseok+keys2
    def getpt(i,k):
        V,d2=Vs[i]
        return V.get(k) if k in V else d2.get(k)
    # precompute arrays: objindex -> (nquad,2)
    valid=[]
    for k in allobjs:
        arr=[]
        ok=True
        for i in range(len(Vs)):
            p=getpt(i,k)
            if p is None or np.isnan(p).any(): ok=False;break
            arr.append(p)
        if ok: valid.append((k,np.array(arr)))
    print('valid aligned objects:',len(valid))
    t0=time.time()
    hits=[]
    # concyc scan: only quadruples mixing inc + orthoworld
    incset=[(k,a) for k,a in valid if k in incs]
    oset=[(k,a) for k,a in valid if k in orthoworld or k in keys2]
    allv=valid
    n=len(allv)
    print('scanning concyc over',n,'objects...')
    cnt=0
    arr=np.array([a for k,a in allv])  # (n, nq, 2)
    nms=[k for k,a in allv]
    incidx=[i for i,k in enumerate(nms) if k in incs]
    orthset=set(orthoworld)
    keyset=set(keys2)
    nq=arr.shape[1]
    Aall=arr
    def ccen_batch(X1,X2,X3):
        A,B,C=X1,X2,X3
        d=2*(A[:,0]*(B[:,1]-C[:,1])+B[:,0]*(C[:,1]-A[:,1])+C[:,0]*(A[:,1]-B[:,1]))
        dm=np.where(np.abs(d)<1e-13,1e-13,d)
        a2=(A*A).sum(1);b2=(B*B).sum(1);c2=(C*C).sum(1)
        ux=(a2*(B[:,1]-C[:,1])+b2*(C[:,1]-A[:,1])+c2*(A[:,1]-B[:,1]))/dm
        uy=(a2*(C[:,0]-B[:,0])+b2*(A[:,0]-C[:,0])+c2*(B[:,0]-A[:,0]))/dm
        return np.stack([ux,uy],1),np.abs(d)>1e-11
    iskey=np.array([x in keyset for x in nms])
    isorth=np.array([x in orthset for x in nms])
    for ii in incidx:
        others=[i for i in range(n) if i!=ii]
        for c1 in range(len(others)):
            for c2 in range(c1+1,len(others)):
                jj,kk=others[c1],others[c2]
                cc,msk=ccen_batch(Aall[ii],Aall[jj],Aall[kk])
                if msk.sum()<nq*0.9: continue
                r=np.linalg.norm(Aall[ii]-cc,axis=1)
                dev=np.abs(np.linalg.norm(Aall-cc[None,:,:],axis=2)-r[None,:])
                dev=dev[:,msk]
                fracs=(dev<1e-9).mean(1)
                cand=np.where(fracs>0.95)[0]
                for ll in cand:
                    if ll in (ii,jj,kk): continue
                    quad=[ii,jj,kk,ll]
                    names=[nms[x] for x in quad]
                    if not isorth[quad].any(): continue
                    if not iskey[quad].any(): continue
                    hits.append((float(fracs[ll]),sorted(names),float(dev[ll].max())))
    # dedupe
    seen=set();uh=[]
    for f,nm,mx in hits:
        t=tuple(nm)
        if t in seen: continue
        seen.add(t);uh.append((f,nm,mx))
    hits=uh
    print('done in',time.time()-t0,'concyc hits:',len(hits))
    for f,nm,mx in sorted(hits,key=lambda x:-x[0])[:30]:
        print(round(f,3),' '.join(nm),'maxdev %.1e'%mx)
    pickle.dump(hits,open('depth2_hits.pkl','wb'))
main()
