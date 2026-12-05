# deeper filter: kill survivors whose terminal objects lie EXACTLY on seed-pair lines
# across all instances (inherited membership), plus homothety-inheritance test.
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

def gen_adj(n,seed):
    return gen_family(n,seed,'adj')

random.seed(23)
# use harmonic for conc hits, adjmet for adj hits — but line membership is what matters, family-generic either way
hq=[build_seeds(P,m) for P,m in gen_harm(6,5)]
hq=[s for s in hq if s]

def seedlines(seeds):
    # all lines through pairs of seeds (12 seeds -> 66 lines)
    L=[]
    for i in range(12):
        for j in range(i+1,12):
            L.append((i,j,seeds[i],seeds[j]))
    return L

def exact_line_memberships(chain,ntail):
    # returns list per terminal object: set of seed-line indices it's exactly on in ALL instances
    mem=[set() for _ in range(ntail)]
    first=True
    for seeds in hq[:5]:
        objs=eval_chain(chain,seeds)
        if objs is None: return None
        tail=objs[-ntail:]
        L=seedlines(seeds)
        cur=[]
        for o in tail:
            s=set()
            for li,(i,j,x,y) in enumerate(L):
                n=np.linalg.norm(y-x)
                if n<1e-9: continue
                if abs(np.cross(y-x,o-x))/n<1e-9: s.add((i,j))
            cur.append(s)
        if first:
            mem=cur;first=False
        else:
            mem=[mem[k]&cur[k] for k in range(ntail)]
    return mem

for logf,ntail in (('chainadj_hits.log',4),('chainconc_hits.log',3)):
    seen=set();clean=[]
    for line in open(logf).read().strip().split('\n'):
        if not line or line in seen: continue
        seen.add(line)
        try:
            if logf=='chainadj_hits.log': chain=ast.literal_eval(line.split(' ',1)[1])
            else: chain=ast.literal_eval(line.rsplit(' [',1)[0].split(' ',1)[1])
        except: continue
        mem=exact_line_memberships(chain,ntail)
        if mem is None: continue
        if all(len(m)==0 for m in mem):
            clean.append(line)
    print(logf,'fully-clean survivors:',len(clean))
    for c in clean[:6]: print('  CLEAN',c[:130])
