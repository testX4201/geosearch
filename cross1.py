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
O=torch.zeros_like(A)
# g5 objects already in d: OBc,ODc,B1f,D1f
# cross tests: unconditional incidences between g5 machine and g3 machine objects
tests={}
tests['colObcQG']=coldev_t(d['OBc'],Q,G)
tests['colOdcPG']=coldev_t(d['ODc'],P,G)
tests['colOQPG']=coldev_t(O,(Q+P)/2,G)
tests['colB1fQ']=coldev_t(d['B1f'],Q,A)
# do centers OBc/ODc relate to circles ANQ/BMP: concurrency of lines
tests['colQPB1f']=coldev_t(Q,P,d['B1f'])
tests['colQPN1']=coldev_t(Q,P,d['N1'])
tests['colQPmidEF']=coldev_t(Q,P,d['midEF'])
# g3 concurrency point vs g5 centers: X1 concurrance on line OBcODc?
cANQ=circum_t(A,N,Q)
tA=tangent_at(cANQ,A)
cBMP=circum_t(B,M,P)
tB=tangent_at(cBMP,B)
X=lineX_t(A,A+tA,C,D)
tests['X_on_OBcODc']=coldev_t(X,d['OBc'],d['ODc'])
tests['X_on_OG']=coldev_t(X,O,G)
tests['X_on_EF']=coldev_t(X,E,F)
# Q,P metric relations
tests['QPeqMN']=(torch.norm(P-Q,dim=-1)-torch.norm(N-M,dim=-1)).abs()
for k,v in tests.items():
    vv=torch.nan_to_num(v.abs(),nan=9.0)
    print(k,'med %.2e frac %.3f'%(vv.median().item(),(vv<1e-8).float().mean().item()))
