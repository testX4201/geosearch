# auto-filter hit logs: kill hits whose terminal objects coincide with seeds or lie
# exactly on trivial lines across ALL instances. Print survivors.
exec(open('chain_adj.py').read().split('random.seed(11)')[0])
import numpy as np, ast

def gen_harm(n,seed):
    r=np.random.RandomState(seed);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        for it in range(60):
            dd=2*np.pi-a-b-cc
            f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
            h=1e-9;dd2=2*np.pi-a-b-(cc+h)
            f2=np.sin(a/2)*np.sin((cc+h)/2)-np.sin(b/2)*np.sin(dd2/2)
            df=(f2-f)/h
            if abs(df)<1e-9: break
            cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4 or cc>5.5: continue
        th=0;pts=[];mids=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            mids.append(np.array([np.cos(th+arc/2),np.sin(th+arc/2)]))
            th+=arc
        quads.append((np.array(pts),mids))
    return quads

random.seed(23)
hq=[build_seeds(P,m) for P,m in gen_harm(8,5)]
hq=[s for s in hq if s]
SEEDN=['A','B','C','D','E','O','Tac','Tbd','Mab','Mbc','Mcd','Mda']

def trivial_flags(chain, ntail):
    # across instances: does terminal object k always coincide with a seed?
    flags=[]
    for seeds in hq[:5]:
        objs=eval_chain(chain,seeds)
        if objs is None: return None
        tail=objs[-ntail:]
        fl=[]
        for o in tail:
            hit=None
            for si,s in enumerate(seeds):
                if np.linalg.norm(o-s)<1e-8: hit=SEEDN[si]
            fl.append(hit)
        flags.append(fl)
    # object coincides with SAME seed in all instances?
    out=[]
    for k in range(ntail):
        vals=[f[k] for f in flags]
        if all(v==vals[0] and v is not None for v in vals): out.append((k,vals[0]))
    return out

import sys
for logf,ntail in (('chainadj_hits.log',4),('chainconc_hits.log',3)):
    surv=0;tot=0
    seen=set()
    try: lines=open(logf).read().strip().split('\n')
    except: continue
    for line in lines:
        if not line or line in seen: continue
        seen.add(line);tot+=1
        try:
            if logf=='chainadj_hits.log':
                chain=ast.literal_eval(line.split(' ',1)[1])
            else:
                parts=line.rsplit(' [',1)
                chain=ast.literal_eval(parts[0].split(' ',1)[1])
        except: continue
        tf=trivial_flags(chain,ntail)
        if tf is None: continue
        if len(tf)==0:
            surv+=1
            if surv<=8: print('SURVIVOR',logf,line[:130])
    print(logf,'total',tot,'survivors(no seed-coincidence)',surv)
