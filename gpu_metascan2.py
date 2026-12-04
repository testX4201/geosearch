# META-SCAN v2 — correct slots: angles AT QUAD VERTICES involving X: angle(X,V1,V2) vertex at V1
# constraint = equality of two such slots; pairs of constraints define X; test angle-sum conclusions
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def angat(P1,V,P2):  # angle P1-V-P2 at V
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    return torch.acos(((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1))

# slots: (vertex, other) meaning angle(X,vertex,other) — at vertex, between X and other vertex
slots=[]
for v in 'ABCD':
    for o in 'ABCD':
        if o!=v:slots.append((v,o))
# 12 slots
def slotval(X,V,slot):
    vv,oo=slot
    return angat(X,V[vv],V[oo])

def solve_X2(P,c1,c2):
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    V={'A':A,'B':B,'C':C,'D':D}
    X=(A+B+C+D)/4
    def resid(X):
        return torch.stack([slotval(X,V,c1[0])-slotval(X,V,c1[1]),slotval(X,V,c2[0])-slotval(X,V,c2[1])],-1)
    for it in range(150):
        r=resid(X).nan_to_num()
        h=1e-6
        Xh1=X.clone();Xh1[:,0]+=h
        Xh2=X.clone();Xh2[:,1]+=h
        J=torch.stack([(resid(Xh1)-r)/h,(resid(Xh2)-r)/h],-1).nan_to_num()
        step=(-torch.linalg.pinv(J)@r.unsqueeze(-1)).squeeze(-1)
        ln=torch.sqrt((step*step).sum(-1,keepdim=True))
        step=torch.where(ln>0.3,step/ln.clamp_min(1e-12)*0.3,step)
        X=(X+step).nan_to_num()
    conv=torch.abs(resid(X)).max(-1).values<1e-5
    return X,conv,V

slotsX=[s for s in slots]
ceq=list(itertools.combinations(range(len(slotsX)),2))
# filter constraints: slots at same vertex are degenerate-ish? no — keep all
cpairs=list(itertools.combinations(range(len(ceq)),2))
print('slots',len(slotsX),'single-constraints',len(ceq),'pairs',len(cpairs))
vp=list(itertools.combinations('ABCD',2))
torch.manual_seed(0)
Ph=gen_harmonic_torch(384,0)
g=torch.Generator(device=dev).manual_seed(1)
ts=torch.rand(384,4,device=dev,generator=g)*5.5
ts,_=torch.sort(ts,1)
Pg=torch.stack([torch.cos(ts),torch.sin(ts)],2)
t0=time.time()
found=[]
# subsample pairs for tractability: all pairs but print only strong
for ci,(i1,i2) in enumerate(cpairs):
    c1=(slotsX[ceq[i1][0]],slotsX[ceq[i1][1]])
    c2=(slotsX[ceq[i2][0]],slotsX[ceq[i2][1]])
    Xh,convh,Vh=solve_X2(Ph,c1,c2)
    Xg,convg,Vg=solve_X2(Pg,c1,c2)
    cf=convh.float().mean().item()
    if cf<0.5:continue
    strong=[]
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        sh=angat(Vh[a],Xh,Vh[b])+angat(Vh[c],Xh,Vh[d])
        sg=angat(Vg[a],Xg,Vg[b])+angat(Vg[c],Xg,Vg[d])
        fh=(torch.abs(sh-np.pi)<3e-3).float().mean().item()
        fg=(torch.abs(sg-np.pi)<3e-3).float().mean().item()
        if fh>0.7 and fg<0.1:strong.append((a+b,c+d,round(fh,2),round(fg,2)))
    if strong:
        print('CONSTR at-%sX%s=at-%sX%s & at-%sX%s=at-%sX%s =>'%(c1[0][0],c1[0][1],c1[1][0],c1[1][1],c2[0][0],c2[0][1],c2[1][0],c2[1][1]),strong,'conv %.2f'%cf)
        found.append((c1,c2,strong))
    if time.time()-t0>1500:
        print('timeout partial at',ci);break
pickle.dump(found,open('/tmp/metascan2.pkl','wb'))
print('time',time.time()-t0,'found',len(found))
