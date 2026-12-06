import torch,time
exec(open('isog_machine.py').read().split('def test_isog')[0])
dev='cuda'
torch.set_default_dtype(torch.float64)
def measure(nbatch=4096,seed0=0):
    """measure battery of isogonal incidence indicators + simple conditions over random cyclic quads;
    mine conditional implications."""
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    n=nbatch
    def lineX(P1,P2,P3,P4):
        d=P2-P1;e=P4-P3
        Mt=torch.zeros(P1.shape[0],2,2,device=dev)
        Mt[:,0,0]=d[:,0];Mt[:,1,0]=d[:,1];Mt[:,0,1]=-e[:,0];Mt[:,1,1]=-e[:,1]
        sol=torch.linalg.solve(Mt,(P3-P1).unsqueeze(-1)).squeeze(-1)
        return P1+sol[:,0].unsqueeze(-1)*d
    def coldev(P,Q,R):
        d=Q-P;e=R-P
        cr=d[...,0]*e[...,1]-d[...,1]*e[...,0]
        return cr.abs()/(torch.norm(d,dim=-1)*torch.norm(e,dim=-1)).clamp(min=1e-12)
    def coinc(P,Q):
        return torch.norm(P-Q,dim=-1)/(torch.norm(P,dim=-1)+1e-9)
    def perp(v): return torch.stack([-v[...,1],v[...,0]],-1)
    th=torch.rand(n,4,device=dev,generator=gen)*6.2832
    pts=torch.stack([torch.cos(th),torch.sin(th)],-1)
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    E=lineX(A,B,C,D);F=lineX(A,D,B,C);G=lineX(A,C,B,D)
    H=lineX(E,E+perp(G-F),F,F+perp(G-E))
    O=torch.zeros_like(A)
    # conditions (cheap indicators): side ratios, angle relations
    def dlen(P,Q): return torch.norm(P-Q,dim=-1)
    conds={}
    conds['harmABCD']=(dlen(A,B)*dlen(C,D)-dlen(B,C)*dlen(A,D)).abs()/(dlen(A,B)*dlen(C,D)+1e-9)
    conds['perpACBD']=((C-A)*(D-B)).sum(-1).abs()/(dlen(A,C)*dlen(B,D)+1e-9)
    conds['eqABCD']=(dlen(A,B)-dlen(C,D)).abs()/(dlen(A,B)+1e-9)
    conds['eqABB C']=(dlen(A,B)-dlen(B,C)).abs()/(dlen(A,B)+1e-9)
    # isogonal conclusions: collinearity triples involving conjugates
    M=O*0  # placeholder objects
    objs={'A':A,'B':B,'C':C,'D':D,'O':O,'midAC':(A+C)/2,'midBD':(B+D)/2}
    isogobjs={}
    for nm,P in objs.items():
        isogobjs['i'+nm]=isogonal(P,E,F,G)
    concl={}
    # for each object pair: coincidence of conjugates
    keys=list(isogobjs)
    for i in range(len(keys)):
        for j in range(i+1,len(keys)):
            concl[f'co_{keys[i]}_{keys[j]}']=coinc(isogobjs[keys[i]],isogobjs[keys[j]])
    # conjugate lies on classical lines: iO on line EF etc
    for nm,P in isogobjs.items():
        concl[f'{nm}_on_EF']=coldev(E,F,P)
        concl[f'{nm}_on_EG']=coldev(E,G,P)
    allm={**conds,**concl}
    names=list(allm)
    Mmat=torch.stack([allm[k] for k in names],1)
    print('measured',Mmat.shape,flush=True)
    eps=1e-8
    inc=(Mmat<eps).float()
    base=inc.mean(0)
    print('implications (P(j|i)>0.9, base_j<0.3, support>=5):',flush=True)
    found=0
    for i in range(len(names)):
        for j in range(len(names)):
            if i==j: continue
            sup=inc[:,i].sum()
            if sup<5: continue
            pij=(inc[:,i]*inc[:,j]).sum()/sup
            if pij>0.9 and base[j]<0.3:
                print(f'  {names[i]} => {names[j]}: P {pij:.2f} base {base[j]:.3f} sup {int(sup)}',flush=True)
                found+=1
    print('cond baseline samples:',{k:round(base[ii].item(),4) for ii,k in enumerate(names[:6])},flush=True)
    print('ISOGCPAIRDONE',found,flush=True)

import sys
totfound=0
for seed in range(int(sys.argv[1]) if len(sys.argv)>1 else 1):
    print("seed round",seed,flush=True)
    measure(seed0=seed*7+1)
print("ALLDONE")
