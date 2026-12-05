# tangency-battery scanner: circle-pair tangencies in conditioned cyclic quads
exec(open("gpu_cs7.py").read().split("if "+"__name"+"__")[0])
import torch,numpy as np,sys

def circle3_t(p1,p2,p3):
    # returns center (B,2) and radius (B,)
    c=circum_t(p1,p2,p3)
    r=torch.norm(p1-c,dim=-1)
    return c,r

def tangdev_t(c1,r1,c2,r2):
    d=torch.norm(c2-c1,dim=-1)
    ext=(d-(r1+r2)).abs()/(r1+r2).clamp(min=1e-12)
    intl=(d-(r1-r2).abs()).abs()/torch.maximum(r1,r2).clamp(min=1e-12)
    return torch.minimum(ext,intl)

def tang_battery(pts,d):
    # build circle inventory from object points
    A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
    O=torch.zeros_like(A)
    objs={'E':d['E'],'F':d['F'],'G':d['G'],'N1':d['N1'],'N2':d['N2'],'MIQ':d['MIQ'],
          'B1f':d['B1f'],'D1f':d['D1f'],'Tab':d['Tab'],'Tcd':d['Tcd'],'Tad':d['Tad'],'Tbc':d['Tbc'],
          'midEF':d['midEF'],'O':O,'A':A,'B':B,'C':C,'D':D}
    # circles through meaningful triples (no vertices-only — those are trivial)
    triples=[('wE','E','N1','G'),('wF','F','N2','G'),('wMIQ','MIQ','E','F'),
             ('wD1','D1f','E','G'),('wB1','B1f','F','G'),('wTab','Tab','Tcd','G'),
             ('wTad','Tad','Tbc','G'),('wEN','E','N1','N2'),('wFN','F','N1','N2'),
             ('wMN','MIQ','N1','N2'),('wME','MIQ','E','G'),('wMF','MIQ','F','G'),
             ('wEF','E','F','G'),('w12','N1','N2','G')]
    circs={}
    psets={}
    for nm,x,y,z in triples:
        try:
            c,r=circle3_t(objs[x],objs[y],objs[z])
            circs[nm]=(c,r)
            psets[nm]={x,y,z}
        except Exception:
            pass
    keys=list(circs)
    out={}
    for i in range(len(keys)):
        for j in range(i+1,len(keys)):
            if len(psets[keys[i]]&psets[keys[j]])>=2: continue
            c1,r1=circs[keys[i]];c2,r2=circs[keys[j]]
            # skip pairs sharing all points / degenerate
            bad=(r1<1e-9)|(r2<1e-9)|(r1>1e6)|(r2>1e6)
            dev=tangdev_t(c1,r1,c2,r2)
            dev=torch.where(bad,torch.full_like(dev,9.0),dev)
            out[f'tang{keys[i]}{keys[j]}']=dev
    # also tangency with circumcircle (unit circle centered O radius 1)
    rU=torch.ones_like(r1)
    for nm in keys:
        c,r=circs[nm]
        dev=tangdev_t(c,r,O,rU)
        dev=torch.where((r<1e-9)|(r>1e6),torch.full_like(dev,9.0),dev)
        out[f'tangO{nm}']=dev
    return out

def scan_tang(cname,B=384,nbatch=4,seed0=0):
    hits={};tot=0
    for nb in range(nbatch):
        g=torch.Generator(device='cpu').manual_seed(seed0*91+nb)
        init=torch.sort(torch.rand(B,3,generator=g)*5.5+0.2,dim=1).values
        ts0=torch.cat([torch.zeros(B,1),init],dim=1).to(dev)
        ts2,conv=solve_batch(ts0,cname)
        tsr=torch.remainder(ts2,2*np.pi)
        tsr,_=torch.sort(tsr,dim=1)
        gaps=torch.diff(torch.cat([tsr,tsr[:,:1]+2*np.pi],dim=1),dim=1).min(dim=1).values
        good=conv&(gaps>0.15)
        tsr=tsr[good]
        if len(tsr)<5: continue
        pts=mkquad_t(tsr)
        d=objs_t(pts)
        magn=torch.stack([torch.norm(d['E'],dim=-1),torch.norm(d['F'],dim=-1)],dim=1).max(1).values
        fin=torch.isfinite(magn)&(magn<40)
        pts=pts[fin]
        if len(pts)<5: continue
        d=objs_t(pts)
        tb=tang_battery(pts,d)
        tot+=len(pts)
        for cn,v in tb.items():
            vv=torch.nan_to_num(v.abs(),nan=9.0)
            hits.setdefault(cn,[]).append((vv<1e-8).float().mean().item())
    real={k:round(float(np.mean(v)),2) for k,v in hits.items() if np.mean(v)>0.5}
    print('TANG',cname,'n',tot,'HITS',real if real else '{}',flush=True)
    return real

if __name__=='__main__':
    print('dev',dev,'tangency scanner',flush=True)
    conds=sys.argv[1:] or ['harm','ortho','parEFAC','bisB']
    for c in conds:
        scan_tang(c)
    print('tangscan done',flush=True)
