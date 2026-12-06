# cross-world + pure-rectangle filtering of survivor theorems
import numpy as np, re, json
from filter_pipeline import *
from tangential_scan import lineX, circle3

txt=open('mined_fullcfg.txt').read()
blocks=txt.split('###')[1:]
res=json.load(open('filter_results.json'))
survivors={}
for r in res:
    if not r['noncyclic'] and not r['coincide']:
        survivors[r['stmt']]=r

def parse_block2(b):
    lines=b.strip().split('\n')
    head=lines[0]
    m=re.match(r'rank ([\d.]+) (\w+): (.+)',head)
    if not m: return None
    rank=float(m.group(1));ty=m.group(2);stmt=m.group(3)
    cfg=[l.strip() for l in lines[1:] if '=' in l]
    return rank,ty,stmt,cfg

# classify config world-membership
def world_sig(cfg):
    ct=';'.join(cfg)
    has_inc='Incenter' in ct
    has_orth='Orthocenter' in ct
    has_refl='Reflection' in ct
    has_proj='Projection' in ct
    has_circ='Circumcenter' in ct
    # does config use the 4-incenter japanese seeds
    jp=all(f'= Incenter(' in l for l in cfg if l.startswith(('E =','F =','G =','H ='))) and 'Incenter' in ct
    has_diag_intersect='IntersectionOfLinesFromPoints(A, C, B, D)' in ct
    return dict(inc=has_inc,orth=has_orth,refl=has_refl,proj=has_proj,circ=has_circ,jp4=jp,diag=has_diag_intersect)

report=[]
for b in blocks:
    pb=parse_block2(b)
    if not pb: continue
    rank,ty,stmt,cfg=pb
    if stmt not in survivors: continue
    ws=world_sig(cfg)
    report.append(dict(rank=rank,ty=ty,stmt=stmt,cfg=cfg,ws=ws,r=survivors[stmt]['rank']))

print('survivor world signatures:')
from collections import Counter
c=Counter((r['ws']['inc'],r['ws']['orth'],r['ws']['refl'],r['ws']['proj'],r['ws']['circ'],r['ws']['diag']) for r in report)
for sig,n in c.most_common(10):
    print(n,'inc' if sig[0] else '', 'orth' if sig[1] else '','refl' if sig[2] else '','proj' if sig[3] else '','circ' if sig[4] else '','diag' if sig[5] else '')
# cross-world = uses incenters AND (orth or proj or refl or diag-intersections)
xw=[r for r in report if r['ws']['inc'] and (r['ws']['orth'] or r['ws']['proj'] or r['ws']['refl'] or r['ws']['diag'])]
print('cross-world candidates:',len(xw))
xw.sort(key=lambda r:-r['rank'])
for r in xw[:10]:
    print(f"  rank{r['rank']:.0f} [{r['ty']}] {r['stmt'][:70]}")
json.dump([{k:v for k,v in r.items() if k!='ws'} for r in xw],open('xw_cands.json','w'))
