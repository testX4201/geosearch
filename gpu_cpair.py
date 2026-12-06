# conditional-pair scan: incidence X => incidence Y detection across random cyclic quad ensemble
import torch,numpy as np,time,sys,pickle
dev='cuda'
torch.set_default_dtype(torch.float64)
exec(open('gpu_cs2.py').read().split('def scan_gpu')[0].replace('def measure_uncond','def _mu'))
def run(nq=200000,nb=2048,seed0=0):
    keys=None
    rows=[]
    t0=time.time()
    done=0
    seed=seed0
    while done<nq:
        g=torch.Generator(device='cpu').manual_seed(seed);seed+=1
        ts=torch.rand(nb,4,generator=g).to(dev)*2*np.pi
        ts=torch.sort(ts,dim=-1).values
        pts=mkquad_t(ts)
        d=objs_t(pts)
        cc=concls_t(pts,d)
        if keys is None: keys=sorted(cc.keys())
        m=torch.stack([torch.nan_to_num(cc[k].abs(),nan=9.0,posinf=9.0) for k in keys],1)  # (nb,nkeys)
        rows.append(m.cpu())
        done+=nb
    M=torch.cat(rows)
    print('matrix',M.shape,'time',time.time()-t0)
    torch.save({'M':M,'keys':keys},'cpair_mat.pt')
    # analysis: for each pair (i,j): P(j small | i small) vs baseline P(j small)
    eps=1e-8
    K=len(keys)
    small=(M<eps)
    base=small.float().mean(0)
    print('baseline small fracs:')
    for k,b in sorted(zip(keys,base),key=lambda kv:-kv[1])[:6]:
        print(f'  {k}: {b.item():.4f}')
    print('conditional implication candidates (P(j|i) > 0.8 with P(j) baseline much lower, support>=3):')
    report=[]
    for i in range(K):
        ni=small[:,i].sum()
        if ni<3: continue
        for j in range(K):
            if i==j: continue
            pij=(small[:,j]&small[:,i]).float().sum()/ni
            if pij>0.8 and base[j]<0.3:
                report.append((keys[i],keys[j],pij.item(),ni.item(),base[j].item()))
                print(f'  {keys[i]} => {keys[j]}: cond {pij.item():.2f} support {ni.item()} base {base[j].item():.4f}')
    print('CPAIRDONE',len(report))
if __name__=='__main__':
    run()
