import torch,sys
exec(open('gpu_cs2.py').read().split('def scan_gpu')[0])
dev='cuda'
torch.set_default_dtype(torch.float64)
def shellmine(nbatch=8192,rounds=6,eps_shell=3e-3,eps_hit=1e-8):
    gen=torch.Generator(device='cpu').manual_seed(42)
    rows=[];crows=[]
    for r in range(rounds):
        init=torch.rand(nbatch,3,generator=gen)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(nbatch,1),init],dim=1).to(dev)
        pts=mkquad_t(ts);d=objs_t(pts);cc=concls_t(pts,d)
        if r==0:
            cnames=list(cc)
        rows.append(torch.stack([cc[k].abs() for k in cnames],1))
        # conditions: metric deviations on pts
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        def dl(P,Q): return torch.norm(P-Q,dim=-1)
        cond={}
        cond['harm']=(dl(A,B)*dl(C,D)-dl(B,C)*dl(A,D)).abs()/(dl(A,B)*dl(C,D)+1e-9)
        cond['eqAB_CD']=(dl(A,B)-dl(C,D)).abs()/(dl(A,B)+1e-9)
        cond['eqAB_BC']=(dl(A,B)-dl(B,C)).abs()/(dl(A,B)+1e-9)
        cond['perpdiag']=((C-A)*(D-B)).sum(-1).abs()/(dl(A,C)*dl(B,D)+1e-9)
        cond['eqAD_BC']=(dl(A,D)-dl(B,C)).abs()/(dl(A,D)+1e-9)
        if r==0: condnames=list(cond)
        crows.append(torch.stack([cond[k] for k in condnames],1))
    M=torch.cat(rows);CM=torch.cat(crows)
    print('matrix',M.shape,'conditions',condnames,flush=True)
    inc=(M<eps_hit).float()
    basej=inc.mean(0)
    found=0
    for ci,cn in enumerate(condnames):
        shell=(CM[:,ci]<eps_shell)
        sup=int(shell.sum().item())
        if sup<30: 
            print(f'{cn}: shell support {sup} too small',flush=True);continue
        for kj in range(len(cnames)):
            inshell=inc[shell,kj].mean().item()
            basev=basej[kj].item()
            if inshell>0.5 and inshell>max(basev*3,0.05):
                print(f'CANDIDATE: {cn} shell => {cnames[kj]}: in-shell {inshell:.3f} vs base {basev:.4f} sup {sup}',flush=True)
                found+=1
    print('SHELLMINEDONE',found,flush=True)
shellmine()
