# META-SCAN: all angle-constraint-pair definitions of interior points X in harmonic quads
# constraints: angle(X,v1,v2)=angle(X,v3,v4) using directed-ish structure; solve pairs; test angle-sum conclusions
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def angat(P1,V,P2):
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    return torch.acos(((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1))

def solve_X2(P,c1,c2):
    # c: (slot1, slot2) each slot=(v1,v2,v3,v4) meaning angle(X,v1,v2)=angle(X,v3,v4)
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    V={'A':A,'B':B,'C':C,'D':D}
    X=(A+B+C+D)/4
    def resid(X):
        out=[]
        for c in (c1,c2):
            s1,s2=c
            out.append(angat(V[s1[0]],X,V[s1[1]])-angat(V[s2[0]],X,V[s2[1]]))
        return torch.stack(out,-1)
    for it in range(150):
        r=resid(X)
        h=1e-6
        Xh1=X.clone();Xh1[:,0]+=h
        Xh2=X.clone();Xh2[:,1]+=h
        J=torch.stack([(resid(Xh1)-r)/h,(resid(Xh2)-r)/h],-1)
        JJ=J.permute(0,2,1)@J+1e-5*torch.eye(2,device=dev)
        step=(-torch.linalg.pinv(J.nan_to_num())@r.unsqueeze(-1).nan_to_num()).squeeze(-1)
        ln=torch.sqrt((step*step).sum(-1,keepdim=True))
        step=torch.where(ln>0.3,step/ln.clamp_min(1e-12)*0.3,step)
        X=(X+step).nan_to_num()
    conv=torch.abs(resid(X)).max(-1).values<1e-5
    return X,conv,V

# constraint slots: angle(X,a,b) for ordered pairs of distinct vertices — meaningful slots are unordered pairs
slots=list(itertools.combinations('ABCD',2))  # 6 slots: angle subtended at X by each vertex pair
# constraint = equality of two DIFFERENT slots. pairs of constraints from C(6,2) choose disjoint-ish
ceq=list(itertools.combinations(range(6),2))  # 15 possible single constraints
cpairs=list(itertools.combinations(range(len(ceq)),2))
print('constraint-pairs:',len(cpairs))
vp=list(itertools.combinations('ABCD',2))
results=[]
torch.manual_seed(0)
Ph=gen_harmonic_torch(512,0)
g=torch.Generator(device=dev).manual_seed(1)
ts=torch.rand(512,4,device=dev,generator=g)*5.5
ts,_=torch.sort(ts,1)
Pg=torch.stack([torch.cos(ts),torch.sin(ts)],2)
t0=time.time()
for ci,(i1,i2) in enumerate(cpairs):
    c1=(slots[ceq[i1][0]],slots[ceq[i1][1]])
    c2=(slots[ceq[i2][0]],slots[ceq[i2][1]])
    # skip degenerate: same constraint twice or slots sharing structure making them dependent
    Xh,convh,Vh=solve_X2(Ph,c1,c2)
    Xg,convg,Vg=solve_X2(Pg,c1,c2)
    # conclusions: angle sums of disjoint vertex pairs = pi
    concl={}
    for (a,b),(c,d) in itertools.combinations(vp,2):
        if set(a+b)&set(c+d):continue
        sh=angat(Vh[a],Xh,Vh[b])+angat(Vh[c],Xh,Vh[d])
        sg=angat(Vg[a],Xg,Vg[b])+angat(Vg[c],Xg,Vg[d])
        fh=(torch.abs(sh-np.pi)<3e-3).float().mean().item()
        fg=(torch.abs(sg-np.pi)<3e-3).float().mean().item()
        concl[(a+b,c+d)]=(fh,fg)
    strong=[k for k,(fh,fg) in concl.items() if fh>0.75 and fg<0.1]
    if strong:
        print('CONSTRAINTS angle%s=angle%s & angle%s=angle%s => SUM-PI on'%(
            ''.join(c1[0]),''.join(c1[1]),''.join(c2[0]),''.join(c2[1])),strong,'harmconv %.2f'%convh.float().mean().item())
    results.append((c1,c2,strong,convh.float().mean().item()))
pickle.dump(results,open('/tmp/metascan.pkl','wb'))
print('time',time.time()-t0)
