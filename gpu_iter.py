import torch,time,sys
dev='cuda'
torch.set_default_dtype(torch.float64)
def scan_iter(nbatch=2048,nb=10,seed0=0):
    """zigzag iteration closure scan on cyclic quads.
    Iteration: X on circumcircle; line through X parallel to a quad-defined direction
    meets circle again at X' — chain through a fixed cycle of directions (d1..dk).
    Test closure X_aftercycle == X_start exactly, or hits on vertices/E/F/G after partial cycles.
    Positive-control-free exploratory probe; any exact closure at rate >> 0 is signal."""
    gen=torch.Generator(device=dev);gen.manual_seed(seed0)
    t0=time.time();tot=0
    # direction cycles: sequences of line-directions defined by quad objects
    hits={'close2':0,'close3':0,'close4':0,'hitv':0}
    n=nbatch
    for bb in range(nb):
        th=torch.rand(n,4,device=dev,generator=gen)*6.2832
        pts=torch.stack([torch.cos(th),torch.sin(th)],-1)  # (n,4,2) on unit circle
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        # directions of the 6 quad lines
        dirs={'AB':B-A,'CD':D-C,'AD':D-A,'BC':C-B,'AC':C-A,'BD':D-B}
        seqs=[['AB','CD'],['AB','CD','AD'],['AB','CD','AD','BC']]
        thx=torch.rand(n,device=dev,generator=gen)*6.2832
        X0=torch.stack([torch.cos(thx),torch.sin(thx)],-1)
        for si,seq in enumerate(seqs):
            X=X0.clone()
            for step in seq:
                dd=dirs[seq[0]].clone()*0+dirs[step]  # direction vector
                # line through X parallel dd meets unit circle again at X2
                # param: X+t dd on circle: t = -2 X.dd/|dd|^2
                dd2=(dd*dd).sum(-1,keepdim=True).clamp(min=1e-12)
                t=-2*(X*dd).sum(-1,keepdim=True)/dd2
                X=X+t*dd  # second intersection (t=0 is X itself)
            dev0=torch.norm(X-X0,dim=-1)
            z=(dev0<1e-9).sum().item()
            hits[f'close{si+2}']+=z
        tot+=n
    print('iter closure scan:',hits,'tot',tot,flush=True)
    print('DONEITER',flush=True)
if __name__=='__main__':
    scan_iter()
