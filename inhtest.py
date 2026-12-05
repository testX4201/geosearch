exec(open("gpu_cs2.py").read().split("if __name__")[0])
import torch,numpy as np
# inline conds4 compRatio
def ratio_on(X,l1,l2):
    return torch.norm(X-l1,dim=-1)/(torch.norm(l2-l1,dim=-1)+1e-300)
def compR(pts,d):
    A,C=d['A'],d['C']
    return ratio_on(d['B1f'],A,C)+ratio_on(d['D1f'],A,C)-1.0
g=torch.Generator(device='cpu').manual_seed(101)
init=torch.rand(400,3,generator=g)*5.5+0.2
init,_=torch.sort(init,dim=1)
ts=torch.cat([torch.zeros(400,1),init],dim=1).to(dev)
gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
ts=ts[gaps>0.2]
ts2=ts.clone()
for it in range(70):
    pts=mkquad_t(ts2)
    d=objs_t(pts)
    v=compR(pts,d)
    if (v.abs()<1e-12).all(): break
    h=1e-6;J=[]
    for i in [1,2,3]:
        t2=ts2.clone();t2[:,i]+=h
        p2=mkquad_t(t2);d2=objs_t(p2)
        v2=compR(p2,d2)
        J.append((v2-v)/h)
    J=torch.stack(J,dim=1)
    JJ=(J*J).sum(1)
    act=(JJ>1e-22)&(v.abs()>=1e-12)
    scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
    dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
    for k,i in enumerate([1,2,3]):
        ts2[:,i]=ts2[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
pts=mkquad_t(ts2)
d=objs_t(pts)
conv=compR(pts,d).abs()<1e-10
tsr=torch.remainder(ts2,2*np.pi);tsr,_=torch.sort(tsr,dim=1)
gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
tsr=tsr[conv&(gaps>0.15)]
pts=mkquad_t(tsr);d=objs_t(pts)
O=torch.zeros_like(d['A'])
n1og=coldev_t(d['N1'],O,d['G'])
print('compRatio solutions',len(tsr),'N1-on-OG med %.2e'%n1og.median().item())
cc=concls_t(pts,d)
print('colO_MIQ_N1 med %.2e'%cc['colO_MIQ_N1'].abs().median().item())
# additional diagnostic: is the family symmetric? gap pairs
gp=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1)
print('gap sample:',[tuple(round(float(x),2) for x in row) for row in gp[:4]])
