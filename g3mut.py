exec(open("gpu_cs7.py").read().split("if __name__")[0])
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
tA,tB,tQ,tP=d['g3tA'],d['g3tB'],d['g3tQ'],d['g3tP']
O=torch.zeros_like(A)
def mutdev(pline1pt,pline1dir,pline2pt,pline2dir,target1,target2):
    X1=lineX_t(pline1pt,pline1pt+pline1dir,target1,target2)
    X2=lineX_t(pline2pt,pline2pt+pline2dir,target1,target2)
    return torch.norm(X1-X2,dim=-1)
tests={
 'mutQPtangCD': mutdev(Q,tQ,P,tP,C,D),       # tangents at Q,P instead concurrent on CD
 'mutQtangCD': mutdev(Q,tQ,B,tB,C,D),        # only A->Q swapped
 'mutPtangCD': mutdev(A,tA,P,tP,C,D),
 'mutAB': mutdev(A,tA,B,tB,A,B),             # concur on AB instead of CD
 'mutEF': mutdev(A,tA,B,tB,E,F),             # concur on EF
 'mutAC': mutdev(A,tA,B,tB,A,C),
 'mutBD': mutdev(A,tA,B,tB,B,D),
}
for k,v in tests.items():
    print(k,'med %.2e frac<1e-8 %.3f'%(v.median().item(),(v<1e-8).float().mean().item()))
# additional: do tangents at A,B meet ON line CD extended always at same point as each other — original. mutations of circles: circle CMQ tangent at C/Q
# positions of Q,P relative: are Q,P constructible simply? check PQ parallel CD or incidences
print('PQ parallel CD:', '%.3f'%((cr(P-Q,D-C)/(torch.norm(P-Q,dim=-1)*torch.norm(D-C,dim=-1)+1e-300)).abs().median().item()))
print('QP collinear G med','%.2e'%coldev_t(Q,P,G).median().item())
print('QP collinear O med','%.2e'%coldev_t(Q,P,O).median().item())
print('MNQP concyc-ish? MN midpoint collinear','%.2e'%coldev_t(M,N,(Q+P)/2).median().item())
