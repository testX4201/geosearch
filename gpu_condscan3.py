# v3: exact IMO-2018/6 point scan — X satisfying BOTH angle constraints, batched Newton solve
# then measure angle-sum relations + validate methodology on the known theorem
import torch,time,itertools,os,pickle
import numpy as np
dev='cuda' if torch.cuda.is_available() else 'cpu'
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'gpu_harm7.py')).read().split("if __name__")[0])

def angat(P1,V,P2):
    d1=P1-V;d2=P2-V
    ln1=torch.sqrt((d1*d1).sum(-1)+1e-18);ln2=torch.sqrt((d2*d2).sum(-1)+1e-18)
    return torch.acos(((d1*d2).sum(-1)/ln1/ln2).clamp(-1,1))

def scan_exactX(tag,seed,n=1024):
    torch.manual_seed(seed)
    if tag=='harmonic':P=gen_harmonic_torch(n,seed)
    else:
        g=torch.Generator(device=dev).manual_seed(seed+99)
        ts=torch.rand(n,4,device=dev,generator=g)*5.5
        ts,_=torch.sort(ts,1)
        P=torch.stack([torch.cos(ts),torch.sin(ts)],2)
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    # Newton solve: r(X) = [ang(X,A,B)-ang(X,C,D), ang(X,B,C)-ang(X,D,A)]
    X=(A+B+C+D)/4
    def resid(X):
        return torch.stack([angat(X,A,B)-angat(X,C,D),angat(X,B,C)-angat(X,D,A)],-1)  # (B,2)
    for it in range(60):
        r=resid(X)
        h=1e-6
        Xh1=X.clone();Xh1[:,0]+=h
        Xh2=X.clone();Xh2[:,1]+=h
        r1=resid(Xh1);r2v=resid(Xh2)
        J=torch.stack([(r1-r)/h,(r2v-r)/h],-1)  # (B,2,2) columns
        try:
            step=torch.linalg.solve(J,-r.unsqueeze(-1)).squeeze(-1)
        except Exception as e:
            print('solve fail');break
        X=X+step
        if torch.abs(r).max()<1e-10:break
    conv=(torch.abs(resid(X)).max(-1).values<1e-6)
    print(tag,'converged frac: %.2f'%conv.float().mean().item())
    # VALIDATION: angle BXA + DXC vs pi
    s=angat(B,X,A)+angat(D,X,C)
    frac180=(torch.abs(s-np.pi)<1e-4).float().mean().item()
    print(tag,'angle BXA+DXC=180 frac: %.3f  mean-sum: %.2f'%(frac180,(s*180/np.pi).mean().item()))
    return X,P

if __name__=='__main__':
    Xh,Ph=scan_exactX('harmonic',0)
    Xg,Pg=scan_exactX('gen',1)
