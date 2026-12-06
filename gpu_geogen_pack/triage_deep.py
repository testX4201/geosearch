import torch, numpy as np
src=open('gpu_verify.py').read().split("if __name__")[0]
exec(src)
surv=torch.load('/tmp/gpu_survivors.pt',weights_only=False)
def replay_general(seed,bi,ops,pargs,largs,lj):
    torch.manual_seed(seed+999)
    B=8192
    ang=torch.sort(torch.rand(B,4,dtype=torch.float32)*6.283185307,dim=1).values
    rad=0.7+0.6*torch.rand(B,4,dtype=torch.float32)
    pts=torch.stack([rad*torch.cos(ang),rad*torch.sin(ang)],dim=-1)
    init=pts[bi].numpy().astype(np.float64)
    T=len(ops)
    P=[init[i] for i in range(4)]+[None]*T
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
                cen,rad2=circ364(p1,p2,p3)
                dd=p2-p1;f=p1-cen
                AA=dd@dd
                if AA<1e-300:r=np.array([np.nan,np.nan])
                else:
                    BB=2*f@dd;CC=f@f-rad2*rad2
                    disc=max(BB*BB-4*AA*CC,0.)
                    sq=disc**.5
                    t1=(-BB+sq)/(2*AA);t2=(-BB-sq)/(2*AA)
                    x1=p1+t1*dd;x2=p1+t2*dd
                    d1=np.linalg.norm(x1-p1);d2=np.linalg.norm(x2-p2)
                    r=x2 if d1>d2 else x1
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
def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-9:return 999.
    return abs(v1[0]*v2[1]-v1[1]*v2[0])/nv
res=[]
for hi,h in enumerate(surv):
    fp64err,h2=h
    kind,bi,idx,err,prog=h2
    seed,ops,pargs,largs,lj=prog
    idx=[int(i) for i in idx]
    worst=0
    for alt in range(3):
        P,L=replay(int(seed)+alt*7,bi,np.array(ops),np.array(pargs),np.array(largs),np.array(lj),'cyclic')
        pts=[P[i] for i in idx]
        if any(np.isnan(p).any() for p in pts): worst=999;break
        worst=max(worst,collv(*pts))
    genworst=0;gennan=False
    for alt in range(3):
        P,L=replay_general(int(seed)+alt*7,bi,np.array(ops),np.array(pargs),np.array(largs),np.array(lj))
        pts=[P[i] for i in idx]
        if any(np.isnan(p).any() for p in pts): gennan=True;break
        genworst=max(genworst,collv(*pts))
    res.append((hi,float(fp64err),worst,None if gennan else genworst,idx))
print('hi | gpu-err | cyclic-verify | general-test')
keep=[]
for hi,err,worst,gw,idx in res:
    if worst>1e-6: tag='FALSEPOS'
    elif gw is not None and gw<1e-9: tag='NONCYCLIC-KILL'
    else: tag='SURVIVOR';keep.append(hi)
    print(hi,'%.0e'%err,'%.1e'%worst,('%.1e'%gw) if gw is not None else 'nan',tag)
print('survivors:',keep)
import pickle
pickle.dump(res,open('/tmp/triage_deep.pkl','wb'))
