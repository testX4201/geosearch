exec(open('chain_scan5.py').read().split('random.seed(43)')[0])
import numpy as np
ops=[('foot',1,8,5),('mid',10,1),('foot',1,5,9),('foot',2,5,6)]

def gen_generic(n,seed):
    r=np.random.RandomState(seed+999);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        dd=2*np.pi-a-b-c
        if dd<0.4: continue
        th=0;pts=[];mids=[]
        for arc in [a,b,c,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            mids.append(np.array([np.cos(th+arc/2),np.sin(th+arc/2)]))
            th+=arc
        quads.append((np.array(pts),mids))
    return quads

for label,gen in (('harmonic',gen_harm),('generic',gen_generic)):
    devs=[]
    quads=gen(10,5)
    for P,m in quads:
        seeds=build_seeds(P,m)
        if seeds is None: continue
        objs=eval_chain(ops,seeds)
        if objs is None: continue
        devs.append(ccdev(objs[12],objs[13],objs[14],objs[15]))
    print(label,['%.2e'%d for d in devs])
