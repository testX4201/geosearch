import torch,numpy as np,itertools,time,pickle
dev='cuda'
exec(open('/tmp/geosearch_repo/gpu_biscan3.py').read().split('slots=[]')[0])
def gen_od(n,seed):
    # orthodiagonal quads: diagonals perpendicular. P=intersection at origin-ish
    # vertices on two perpendicular lines through intersection point
    g=torch.Generator(device=dev).manual_seed(seed+300)
    d=torch.rand(n,4,device=dev,generator=g)*0.8+0.2  # distances along axes
    ang=torch.rand(n,device=dev,generator=g)*6.28318  # rotation
    flip=torch.rand(n,2,device=dev,generator=g)>0.5
    # A=(d0,0) along diag1, C=(-d2,0) other direction; B=(0,d1),D=(0,-d3) diag2 perpendicular
    A=torch.stack([d[:,0],torch.zeros(n,device=dev)],-1)
    C=torch.stack([-d[:,2],torch.zeros(n,device=dev)],-1)
    B=torch.stack([torch.zeros(n,device=dev),d[:,1]],-1)
    D=torch.stack([torch.zeros(n,device=dev),-d[:,3]],-1)
    ca=torch.cos(ang);sa=torch.sin(ang)
    def rot(P):
        return torch.stack([ca*P[:,0]-sa*P[:,1],sa*P[:,0]+ca*P[:,1]],-1)
    tr=torch.rand(n,2,device=dev,generator=g)*0.3
    return torch.stack([rot(A)+tr,rot(B)+tr,rot(C)+tr,rot(D)+tr],1)
slots=[]
for v in 'ABCD':
    for o in 'ABCD':
        if o!=v:slots.append((v,o))
ceq=list(itertools.combinations(range(len(slots)),2))
cpairs=list(itertools.combinations(range(len(ceq)),2))
torch.manual_seed(0)
P=gen_od(1400,0)
print('orthodiagonal scan v1 conv check: convex frac %.2f'%convex_mask(P).float().mean().item(),flush=True)
t0=time.time()
found=[]
vp=list(itertools.combinations('ABCD',2))
# autokill: skip bisector-type constraint systems (slots sharing same vertex pair reversed)
def is_bisector(c):
    return c[0][0]==c[1][1] and c[0][1]==c[1][0]
for ci,(i1,i2) in enumerate(cpairs):
    c1=(slots[ceq[i1][0]],slots[ceq[i1][1]])
    c2=(slots[ceq[i2][0]],slots[ceq[i2][1]])
    if is_bisector(c1) or is_bisector(c2): continue
    X,conv,V=solve_X2(P,c1,c2)
    cf=conv.float().mean().item()
    if cf<0.3:continue
    strong=[]
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        dd=torch.abs(angat(V[a],X,V[b])-angat(V[c],X,V[d]))
        fe=((dd<3e-3)&conv).float().sum().item()/max(conv.float().sum().item(),1)
        if fe>0.7:strong.append(('EQ'+a+b,c+d,round(fe,2)))
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        s=angat(V[a],X,V[b])+angat(V[c],X,V[d])
        fh=(torch.abs(s-np.pi)<3e-3)&conv
        fr=fh.float().sum().item()/max(conv.float().sum().item(),1)
        if fr>0.7:strong.append(('SUP'+a+b,c+d,round(fr,2)))
    if strong:
        print('HIT',c1,c2,strong,'conv %.2f'%cf,flush=True)
        found.append((c1,c2,strong))
    if time.time()-t0>2700:print('timeout at',ci,flush=True);break
pickle.dump(found,open('/tmp/odscan.pkl','wb'))
print('done time',time.time()-t0,'found',len(found),flush=True)
