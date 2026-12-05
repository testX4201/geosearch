exec(open("gpu_cs8.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np
g=torch.Generator(device='cpu').manual_seed(13)
init=torch.rand(400,3,generator=g)*5.5+0.2
init,_=torch.sort(init,dim=1)
ts=torch.cat([torch.zeros(400,1),init],dim=1).to(dev)
gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
ts=ts[gaps>0.2]
ts,conv=solve8_batch(ts,'PQparCD')
ts=torch.remainder(ts,2*np.pi);ts,_=torch.sort(ts,dim=1)
gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
ts=ts[conv&(gaps>0.15)]
pts=mkquad_t(ts)
d=g3machine(pts)
A,B,C,D=d['A'],d['B'],d['C'],d['D']
E,F,G=d['E'],d['F'],d['G']
Q,P,M,N=d['Q'],d['P'],d['Mg3'],d['Ng3']
print('n',len(ts))
print('|E| magnitude med %.1f'%torch.norm(E,dim=-1).median().item())
print('AB parallel CD med %.2e'%(cr(B-A,D-C)/(torch.norm(B-A,dim=-1)*torch.norm(D-C,dim=-1))).abs().median().item())
print('gap sample:',[tuple(round(float(x),2) for x in row) for row in torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1)][:4])
# isosceles trapezoid? gap0 vs gap2 equality
gp=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1)
print('kite/trapezoid symmetry (gap0-gap2)+(gap1-gap3) med %.3f'%((gp[:,0]-gp[:,2]).abs()+(gp[:,1]-gp[:,3]).abs()).median().item())
# direct verify cycQPMN on cpu for one instance
tt=ts[0].cpu().numpy()
print('angles:',tt)
