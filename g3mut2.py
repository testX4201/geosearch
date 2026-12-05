exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np
g=torch.Generator(device='cpu').manual_seed(9)
init=torch.rand(1024,3,generator=g)*5.5+0.2
init,_=torch.sort(init,dim=1)
ts=torch.cat([torch.zeros(1024,1),init],dim=1).to(dev)
gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
ts=ts[gaps>0.25]
pts=mkquad_t(ts)
d=g3machine(pts)
A,B,C,D=d['A'],d['B'],d['C'],d['D']
E,F,G=d['E'],d['F'],d['G']
Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
def muttang(circlepts,tangpt,other_tangpt,othercirc,line1,l2):
    c1=circum_t(*circlepts)
    t1=tangent_at(c1,tangpt)
    c2=circum_t(*othercirc)
    t2=tangent_at(c2,other_tangpt)
    X1=lineX_t(tangpt,tangpt+t1,line1,l2)
    X2=lineX_t(other_tangpt,other_tangpt+t2,line1,l2)
    return torch.norm(X1-X2,dim=-1)
tests={
 'CMQ_DMP_CD': muttang((C,M,Q),Q,P,(D,M,P),C,D),
 'ANQ_CMQ_CD': muttang((A,N,Q),Q,Q,(C,M,Q),C,D),
 'BNQ_ANP_CD': muttang((B,N,Q),Q,P,(A,N,P),C,D),
 'ANQ_BMP_AB': muttang((A,N,Q),A,B,(B,M,P),A,B),
 'ANQ_BMP_EF': muttang((A,N,Q),A,B,(B,M,P),E,F),
 'ANQ_BMP_PQ': muttang((A,N,Q),A,B,(B,M,P),P,Q),
 'ADQ_BCP_CD': muttang((A,D,Q),A,B,(B,C,P),C,D),
 'ANQ_BMP_OG': muttang((A,N,Q),A,B,(B,M,P),O:=torch.zeros_like(A),G),
}
for k,v in tests.items():
    print(k,'med %.2e frac %.3f'%(v.median().item(),(v<1e-8).float().mean().item()))
