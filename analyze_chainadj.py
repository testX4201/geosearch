# auto-analyze chainadj hits: test terminal objects for trivial memberships
# (on diagonal/side lines, coinciding with seeds, mid-on-same-line inherited collinearity)
exec(open('chain_adj.py').read().split('random.seed(11)')[0])
import numpy as np, ast

random.seed(11)
adjq=[build_seeds(P,m) for P,m in gen_family(14,5,'adj')]
adjq=[s for s in adjq if s]
SEEDN=['A','B','C','D','E','O','Tac','Tbd','Mab','Mbc','Mcd','Mda']
# canonical lines to test membership: diagonals AC,BD; sides AB,BC,CD,DA; perp bisectors via O-arc-mids; tangent lines
def linepairs(seeds):
    A,B,C,D,E,O,Tac,Tbd,Mab,Mbc,Mcd,Mda=seeds[:12]
    return {'AC':(A,C),'BD':(B,D),'AB':(A,B),'BC':(B,C),'CD':(C,D),'DA':(D,A),
            'OTac':(O,Tac),'OTbd':(O,Tbd),'OMab':(O,Mab),'OMbc':(O,Mbc),'OMcd':(O,Mcd),'OMda':(O,Mda),
            'ETac':(E,Tac),'ETbd':(E,Tbd)}

def member_dev(p,lp):
    best=(9,'')
    for nm,(x,y) in lp.items():
        d=coldev(x,y,p)/max(np.linalg.norm(y-x),1e-9)
        if d<best[0]: best=(d,nm)
    return best

def analyze(chain):
    # uses first instance
    seeds=adjq[0]
    objs=eval_chain(chain,seeds)
    if objs is None: return 'evalfail'
    lp=linepairs(seeds)
    tail=objs[-4:]
    out=[]
    for k,o in enumerate(tail):
        idx=len(objs)-4+k
        # coincidence with seed
        coinc=None
        for si,s in enumerate(seeds):
            if np.linalg.norm(o-s)<1e-9: coinc=SEEDN[si]
        md=member_dev(o,lp)
        out.append((idx,coinc,md))
    return out

import sys
seen=set()
for line in open('chainadj_hits.log'):
    line=line.strip()
    if not line or line in seen: continue
    seen.add(line)
    kind=line.split(' ',1)[0]
    chain=ast.literal_eval(line.split(' ',1)[1])
    print(kind, analyze(chain), chain[:2],'...')
