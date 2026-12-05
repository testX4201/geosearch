# ratio-condition scanner: metric ratio relations among constructed lengths (2022G3 shape)
exec(open('gpu_cs2.py').read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def ratio_on(X,l1,l2):
    # signed position ratio |X-l1|/|l2-l1|
    return torch.norm(X-l1,dim=-1)/(torch.norm(l2-l1,dim=-1)+1e-300)

def objs4_t(pts):
    return objs_t(pts)

def conds4_t(pts,d):
    out={}
    A,B,C,D=d['A'],d['B'],d['C'],d['D']
    E,F,G=d['E'],d['F'],d['G']
    # complementary ratio conditions on diagonal AC (2022G3 shape): pos(B1f) vs pos(D1f) complement to 1
    rB=ratio_on(d['B1f'],A,C)
    rD=ratio_on(d['D1f'],A,C)
    out['compRatio']=rB+rD-1.0
    out['eqRatio']=rB-rD
    # ratios along diagonals at G: |GA|/|GC| equals |GB|/|GD|? (harmonic-adjacent metric)
    ga=torch.norm(G-A,dim=-1);gc=torch.norm(G-C,dim=-1);gb=torch.norm(G-B,dim=-1);gd=torch.norm(G-D,dim=-1)
    out['ratG1']=ga/gc-gb/gd
    out['ratG2']=ga/gc-(gb/gd)**2
    # power-type: GA*GC = GB*GD is ALWAYS true (intersecting chords!) skip
    # side ratio conditions
    la=torch.norm(B-A,dim=-1);lb=torch.norm(C-B,dim=-1);lc=torch.norm(D-C,dim=-1);ld=torch.norm(A-D,dim=-1)
    out['ratSides1']=la/lc-lb/ld
    out['ratSides2']=la/lb-lc/ld
    out['ratSides3']=la*lc/(lb*ld)-2.0
    # tangent segment equality from E: EA? hmm E on AB/CD — tangent lengths from Tab: |Tab-A|=|Tab-B| ALWAYS (tangents). skip
    # diagonal ratio complementary at G: GA/GC + GB/GD = const
    out['ratGsum']=ga/gc+gb/gd-2.0
    # X_EF position ratio vs N1
    XEF=lineX_t(E,F,A,C)
    out['ratXEF']=ratio_on(XEF,A,C)-0.5
    return out

def scan4(cname,B=400,nbatch=5):
    hits={}
    tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(nb*13+101)
        init=torch.rand(B,3,generator=g)*5.5+0.2
        init,_=torch.sort(init,dim=1)
        ts=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        gaps=torch.diff(torch.cat([ts,ts[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        ts=ts[gaps>0.2]
        if len(ts)<8: continue
        ts2=ts.clone()
        for it in range(70):
            pts=mkquad_t(ts2)
            d=objs4_t(pts)
            v=conds4_t(pts,d)[cname]
            if (v.abs()<1e-12).all(): break
            h=1e-6
            J=[]
            for i in [1,2,3]:
                t2=ts2.clone();t2[:,i]+=h
                p2=mkquad_t(t2);d2=objs4_t(p2)
                v2=conds4_t(p2,d2)[cname]
                J.append((v2-v)/h)
            J=torch.stack(J,dim=1)
            JJ=(J*J).sum(1)
            act=(JJ>1e-22)&(v.abs()>=1e-12)
            scale=torch.where(act,-v/(JJ+1e-300),torch.zeros_like(v))
            dts=torch.clamp(J*scale.unsqueeze(1),-0.5,0.5)
            for k,i in enumerate([1,2,3]):
                ts2[:,i]=ts2[:,i]+torch.where(act,dts[:,k],torch.zeros_like(v))
        pts=mkquad_t(ts2)
        d=objs4_t(pts)
        conv=conds4_t(pts,d)[cname].abs()<1e-10
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        tsr=tsr[good]
        if len(tsr)<3: continue
        pts=mkquad_t(tsr)
        d=objs4_t(pts)
        cc=concls_t(pts,d)
        tot+=len(tsr)
        for cn,v in cc.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    return hits,tot

if __name__=='__main__':
    print('dev',dev,flush=True)
    uc=measure_uncond()
    for cname in sys.argv[1:] or ['compRatio','eqRatio','ratG1','ratG2','ratSides1','ratSides2','ratSides3','ratGsum','ratXEF']:
        hits,tot=scan4(cname)
        real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.8 and uc.get(k,{}).get('frac',0)<0.1 and not k.startswith('ctrl')}
        ctrls={k:round(float(np.mean(v)),2) for k,v in hits.items() if k.startswith('ctrl') and np.mean(v)>0.5}
        print('cond',cname,'n',tot,'HITS',real,'ctrls',ctrls,flush=True)
