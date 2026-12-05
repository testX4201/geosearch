# concurrence scan: triples of lines (through pairs of constructed/seed points) concurrent.
# harmonic family, generic-cyclic filter in-scan. Untried incidence shape.
exec(open('chain_adj.py').read().split('random.seed(11)')[0])
import numpy as np, random, time

def gen_harm(n,seed):
    r=np.random.RandomState(seed);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        for it in range(60):
            dd=2*np.pi-a-b-cc
            f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
            h=1e-9
            dd2=2*np.pi-a-b-(cc+h)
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

def gen_gen(n,seed):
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

def concdev(P1,P2,P3,P4,P5,P6):
    # deviation of concurrence of lines P1P2,P3P4,P5P6:
    x=lineX(P1,P2,P3,P4)
    if x is None: return 9
    d=coldev(P5,P6,x)/max(np.linalg.norm(P6-P5),1e-9)
    return d

random.seed(23)
hq=[build_seeds(P,m) for P,m in gen_harm(14,5)]
hq=[s for s in hq if s]
gq=[build_seeds(P,m) for P,m in gen_gen(14,5)]
gq=[s for s in gq if s]
print('instances',len(hq),len(gq),flush=True)

def testhit(chain):
    res={}
    for fam,ss in (('harm',hq),('gen',gq)):
        devs=[]
        for seeds in ss:
            objs=eval_chain(chain,seeds)
            if objs is None or len(objs)<15: return None
            t=objs[-3:]  # last three constructed
            mind=min(np.linalg.norm(t[i]-t[j]) for i in range(3) for j in range(i+1,3))
            if mind<0.02: return None
            # lines: seed pair lines involving constructed points: test concurrence of
            # line (t0, seeds[s1]), (t1, seeds[s2]), (t2, seeds[s3]) for a FIXED random seed triple attached to chain — encoded in chain as extra tuple
            devs.append(objs)
        res[fam]=devs
    return res

t0=time.time();nh=0;nt=0
f=open('chainconc_hits.log','a')
while time.time()-t0<2400:
    nt+=1
    depth=random.choice([3,4])
    chain=[]
    for d in range(depth):
        op=random.choice(['lx','secX','mid','foot'])
        maxidx=11+d
        if op=='lx': chain.append(('lx',)+tuple(random.sample(range(maxidx+1),4)))
        elif op=='secX': chain.append(('secX',random.randint(0,maxidx),random.randint(0,3)))
        elif op=='mid': chain.append(('mid',)+tuple(random.sample(range(maxidx+1),2)))
        else: chain.append(('foot',random.randint(0,maxidx),*random.sample(range(maxidx+1),2)))
    # random seed partners for the three lines
    sp=random.sample(range(12),3)
    def alld(ss):
        out=[]
        for seeds in ss:
            objs=eval_chain(chain,seeds)
            if objs is None or len(objs)<12+depth: return None
            t=objs[-3:]
            mind=min(np.linalg.norm(t[i]-t[j]) for i in range(3) for j in range(i+1,3))
            if mind<0.02: return None
            # skip if any constructed coincides with its line partner
            if min(np.linalg.norm(t[k]-seeds[sp[k]]) for k in range(3))<0.02: return None
            out.append(concdev(t[0],seeds[sp[0]],t[1],seeds[sp[1]],t[2],seeds[sp[2]]))
        return out
    dh=alld(hq);dg=alld(gq)
    if dh is None or dg is None: continue
    if max(dh)<1e-9 and max(dg)>1e-3:
        nh+=1
        f.write(f'conc {chain} {sp}\n');f.flush()
        print('HIT',chain,sp,'h',max(dh),'g',max(dg),flush=True)
    if nt%2000==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE',nt,nh,flush=True)
