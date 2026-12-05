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
def cc_isect(c1,r1,c2,r2,known):
    dd=c2-c1
    dist=torch.norm(dd,dim=-1,keepdim=True)
    aa=(r1*r1-r2*r2+dist*dist)/(2*dist+1e-300)
    hh=torch.sqrt(torch.clamp(r1*r1-aa*aa,min=0.0))
    xm=c1+aa*dd/(dist+1e-300)
    perp=torch.stack([-dd[...,1],dd[...,0]],dim=-1)/(dist+1e-300)
    cand1=xm+hh*perp
    cand2=xm-hh*perp
    if known is None:
        return cand1
    pick=(torch.norm(cand1-known,dim=-1)>torch.norm(cand2-known,dim=-1))
    return torch.where(pick.unsqueeze(-1),cand1,cand2)
# circles ANQ and BMP: intersect at second point Z
c1=circum_t(A,N,Q);r1=torch.norm(A-c1,dim=-1,keepdim=True)
c2=circum_t(B,M,P);r2=torch.norm(B-c2,dim=-1,keepdim=True)
Z=cc_isect(c1,r1,c2,r2,None)
# circles ADQ and BCP intersect? they pass through... ADQ through A,D,Q; BCP through B,C,P
c3=circum_t(A,D,Q);r3=torch.norm(A-c3,dim=-1,keepdim=True)
c4=circum_t(B,C,P);r4=torch.norm(B-c4,dim=-1,keepdim=True)
# do circles ADQ,BCP intersect at all — their known intersections: none shared trivially. measure second intersection Z2 props
Z2=cc_isect(c3,r3,c4,r4,None)
print('Z (ANQ∩BMP second):')
print('  col Z,G,O med %.2e'%coldev_t(Z,G,O).median().item())
print('  Z on CD med %.2e'%coldev_t(Z,C,D).median().item())
print('  Z on circumcircle med %.2e'%(torch.norm(Z,dim=-1)-1).abs().median().item())
print('  col Z,M,N med %.2e'%coldev_t(Z,M,N).median().item())
print('Z2 (ADQ∩BCP):')
print('  col Z2,G,O med %.2e'%coldev_t(Z2,G,O).median().item())
print('  Z2 on circ med %.2e'%(torch.norm(Z2,dim=-1)-1).abs().median().item())
print('  col Z2,P,Q med %.2e'%coldev_t(Z2,P,Q).median().item())
print('  col Z2,Z,G med %.2e'%coldev_t(Z2,Z,G).median().item())
# radical axis of the two circle pairs: does it pass through notable points
print('  col P,Z2,lineAB? med %.2e'%coldev_t(Z2,A,B).median().item())
