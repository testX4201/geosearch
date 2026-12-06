"""fp64 CPU replay verification of GPU scan hits."""
import numpy as np, torch, sys
from collections import Counter

def line_pp64(p,q):
    a=p[1]-q[1];b=q[0]-p[0];c=p[0]*q[1]-q[0]*p[1]
    n=max((a*a+b*b)**.5,1e-300)
    return np.array([a/n,b/n,c/n])
def inter64(l1,l2):
    a1,b1,c1=l1;a2,b2,c2=l2
    w=a1*b2-a2*b1
    if abs(w)<1e-300:w=1e-300
    return np.array([(b1*c2-b2*c1)/w,(c1*a2-c2*a1)/w])
def circ364(p,q,r):
    d=2*(p[0]*(q[1]-r[1])+q[0]*(r[1]-p[1])+r[0]*(p[1]-q[1]))
    if abs(d)<1e-300:d=1e-300
    p2,q2,r2=p@p,q@q,r@r
    ux=(p2*(q[1]-r[1])+q2*(r[1]-p[1])+r2*(p[1]-q[1]))/d
    uy=(p2*(r[0]-q[0])+q2*(p[0]-r[0])+r2*(q[0]-p[0]))/d
    c=np.array([ux,uy])
    return c,np.linalg.norm(c-p)
def ortho64(p,q,r):
    d1=r-q;d2=r-p
    a1=np.array([-d1[1],d1[0]]);a2=np.array([-d2[1],d2[0]])
    return inter64(line_pp64(p,p+a1),line_pp64(q,q+a2))
def incenter64(p,q,r):
    a=np.linalg.norm(q-r);b=np.linalg.norm(p-r);c=np.linalg.norm(p-q)
    return (a*p+b*q+c*r)/(a+b+c)
def proj64(pt,ln):
    a,b,c=ln
    d=(a*pt[0]+b*pt[1]+c)/(a*a+b*b)
    return pt-np.array([d*a,d*b])
def refl64(pt,ln):
    a,b,c=ln
    d=(a*pt[0]+b*pt[1]+c)/(a*a+b*b)
    return pt-2*np.array([d*a,d*b])

def replay(seed,bi,ops,pargs,largs,lj,kind,T=None):
    if T is None: T=len(ops)
    # regenerate the exact initial config for batch element bi
    torch.manual_seed(seed+999)
    B=8192
    if kind=='cyclic':
        ang=torch.sort(torch.rand(B,4,dtype=torch.float32)*6.283185307,dim=1).values
        pts=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    else:
        ang=torch.sort(torch.rand(B,4,dtype=torch.float32)*6.283185307,dim=1).values
        rad=0.7+0.6*torch.rand(B,4,dtype=torch.float32)
        pts=torch.stack([rad*torch.cos(ang),rad*torch.sin(ang)],dim=-1)
    init=pts[bi].numpy().astype(np.float64)
    P=[init[i] for i in range(4)]+[None]*(T)
    sides=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    L=[line_pp64(init[i],init[j]) for i,j in sides]+[None]*T
    for step in range(T):
        cur_n=4+step;cur_nl=6+step
        op=int(ops[step])
        i1,i2,i3=[int(x)%cur_n for x in pargs[step]]
        l1i,l2i=[int(x)%cur_nl for x in largs[step]]
        def gp(i):return P[i] if P[i] is not None else np.array([np.nan,np.nan])
        p1,p2,p3=gp(i1),gp(i2),gp(i3)
        ln1=L[l1i] if L[l1i] is not None else np.array([np.nan]*3)
        ln2=L[l2i] if L[l2i] is not None else np.array([np.nan]*3)
        try:
            if op==0:r=inter64(ln1,ln2)
            elif op==1:r=(p1+p2)/2
            elif op==2:r=ortho64(p1,p2,p3)
            elif op==3:r=incenter64(p1,p2,p3)
            elif op==4:r=(p1+p2+p3)/3
            elif op==5:r=proj64(p1,ln1)
            elif op==6:r=refl64(p1,ln1)
            elif op==7:r=circ364(p1,p2,p3)[0]
            elif op==8:
                cen,rad=circ364(p1,p2,p3)
                dd=p2-p1;f=p1-cen
                AA=dd@dd
                if AA<1e-300:r=np.array([np.nan,np.nan])
                else:
                    BB=2*f@dd;CC=f@f-rad*rad
                    disc=max(BB*BB-4*AA*CC,0.)
                    sq=disc**.5
                    t1=(-BB+sq)/(2*AA);t2=(-BB-sq)/(2*AA)
                    x1=p1+t1*dd;x2=p1+t2*dd
                    d1=np.linalg.norm(x1-p1);d2=np.linalg.norm(x2-p2)
                    r=x2 if d1>d2 else x1
            if (op in (1,2,3,4,7,8) and (i1==i2 or (op!=1 and (i1==i3 or i2==i3)))) and op!=0:
                r=np.array([np.nan,np.nan])
        except Exception:
            r=np.array([np.nan,np.nan])
        P[4+step]=r
        j1,j2=[int(x)%(cur_n+1) for x in lj[step]]
        q1,q2=gp(j1),P[4+step] if j2==cur_n else gp(j2)
        if j1==cur_n:q1=P[4+step]
        if j2==cur_n:q2=P[4+step]
        try:L[6+step]=line_pp64(q1,q2)
        except Exception:L[6+step]=np.array([np.nan]*3)
    return P,L

def verify_hit(h):
    kind,bi,idx,err,prog=h
    seed,ops,pargs,largs,lj=prog
    P,L=replay(int(seed),bi,np.array(ops),np.array(pargs),np.array(largs),np.array(lj),'cyclic')
    pts=[P[i] for i in idx]
    if any(np.isnan(p).any() for p in pts):return 999.
    if kind=='coll':
        a,b,c=pts
        v1,v2=b-a,c-a
        nv=np.linalg.norm(v1)*np.linalg.norm(v2)
        if nv<1e-9:return 999.
        return abs(v1[0]*v2[1]-v1[1]*v2[0])/nv
    else:
        a,b,c,d=pts
        M=np.array([2*(b-a),2*(c-a)])
        try:o=np.linalg.solve(M,np.array([b@b-a@a,c@c-a@a]))
        except:return 999.
        rad=np.linalg.norm(a-o)
        return abs(np.linalg.norm(d-o)-rad)/max(rad,1e-9)

if __name__=='__main__':
    hits=torch.load('/tmp/gpu_hits2.pt',weights_only=False)
    print('verifying',len(hits),'hits in fp64...')
    surv=[]
    for n,h in enumerate(hits):
        e=verify_hit(h)
        if e<1e-8:surv.append((e,h))
    print('fp64-exact survivors:',len(surv))
    surv.sort(key=lambda x:x[0])
    torch.save(surv,'/tmp/gpu_survivors.pt')
    # summarize programs of survivors: op sequences
    opsigs=Counter()
    for e,h in surv:
        ops=h[4][1]
        opsigs[tuple(ops)]+=1
    print('distinct op-seq among survivors:',len(opsigs))
    for s,c in opsigs.most_common(10):print(c,s)
