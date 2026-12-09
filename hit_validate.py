"""Continuous lane-aware validation of simple vertex hits from miner logs."""
import ast,glob,hashlib,json,os,re,sys,time,traceback
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import lanevalidate
import gpu_miner
from poly_triager import target_res

PRIO={'xoncirc':0,'vconcyc4':0,'tconcyc':0,'tcoll':1,'vcoll':1,'concyc':2,'linecoin':3,'pencil':4,'mid':5,'vmid':6,'vareasum':7,'vptol':8,'vprod3':9,'vprod':10,'vsum':11,'varea':12,'veq':13,'vperp':14,'on':15,'perp':16,'para':17,'coll3':18,'vang':1,'vpara':2}
DONE=set()
OUT='validation_results.jsonl'
SHARD=int(os.environ.get('HV_SHARD','0'));NSHARDS=int(os.environ.get('HV_NS','1'))
if os.path.exists(OUT):
    for line in open(OUT):
        try:
            r=json.loads(line);DONE.add(r['key'])
        except Exception:pass

def prescreen_trivial(conds,n,h,lane):
    try:
        skip={'F'} if lane=='in' else frozenset()
        im,aug=gpu_miner.implied_equalities_metric(conds,n)
        if any(c[0]=='cyc4' for c in conds):
            import mixed_miner
            aug=list(aug)
            for c0 in conds:
                if c0[0]=='cyc4':
                    for ak in sorted(mixed_miner.cyc_quad_anglekeys(c0[1])):aug.append(('ang',ak[0],ak[1]))
        if h[0]=='vang' and (gpu_miner.input_implies_angle_equality(aug,h[1],h[2]) or gpu_miner.fan_angle_linear_trivial(aug,h[1],h[2],n,skip_centers=skip)):return 'angle-closure'
        if gpu_miner.circumcenter_pencil_trivial(aug,h,n):return 'circumcenter-pencil'
        if gpu_miner.supplementary_chord_concyc_trivial(aug,h,n):return 'supplementary-chord'
        if gpu_miner.area_angle_product_trivial(aug,h,n):return 'sine-area-product'
        if gpu_miner.hidden_parallel_scan_trivial(aug,h,n):return 'hidden-parallel'
        if gpu_miner.side_angle_collinearity_trivial(aug,h,n):return 'side-angle-coll'
        if gpu_miner.equal_side_chain_trivial(aug,n):return 'equal-side-chain'
        if gpu_miner.equichain_product_trivial(aug,n):return 'equichain-product'
    except Exception:
        return None
    return None

def parse_file(path):
    rows=[]
    try:lines=open(path).read().splitlines()
    except:return rows
    base=os.path.basename(path)
    lane='tg' if base.startswith('tg') else ('mx' if base.startswith('mx') else ('in' if base.startswith(('if','in')) else 'g'))
    i=0
    while i<len(lines):
        l=lines[i]
        if ' CONDS ' not in l:
            i+=1;continue
        tag=l.split(' CONDS ',1)[0]
        try:conds=ast.literal_eval(l.split(' CONDS ',1)[1].split(' VHITS')[0])
        except Exception:i+=1;continue
        hits=[];j=i+1
        while j<len(lines) and lines[j].startswith(('  VHIT','  AHIT','  OHIT')):
            try:hits.append(ast.literal_eval(lines[j].strip().split(' ',2)[2]))
            except Exception:pass
            j+=1
        simple=[h for h in hits if h and h[0] in PRIO and PRIO[h[0]]<50]
        simple.sort(key=lambda h:PRIO[h[0]])
        nn=6 if lane=='in' or tag.endswith('-n6') else 5
        simple=[h for h in simple if not prescreen_trivial(conds,nn,h,lane)]
        if simple:rows.append((lane,tag,conds,simple[:2]))
        i=j
    return rows

def vals_for(conds,n,h,lane,seed):
    solve=lanevalidate.solver_for(lane)
    try:
        inst=solve(conds,seed=seed,batch=640,need=4) if lane=='in' else solve(conds,n,seed=seed,batch=640,need=4)
    except Exception:
        return {'error':traceback.format_exc(limit=1)}
    full=[]
    for P in inst:
        try:full.append(float(target_res(P,h)))
        except Exception:pass
    rel=[]
    for k,c in enumerate(conds):
        sub=[x for jj,x in enumerate(conds) if jj!=k];vals=[]
        for sd in range(seed+101+37*k,seed+105+37*k):
            try:
                z=solve(sub,seed=sd,batch=384,need=2) if lane=='in' else solve(sub,n,seed=sd,batch=384,need=2)
                vals += [float(target_res(P,h)) for P in z[:2] if target_res(P,h)<100]
            except Exception:pass
            if len(vals)>=2:break
        rel.append({'cond':repr(c),'vals':vals,'exact':bool(vals) and max(vals)<1e-8})
    return {'nfull':len(inst),'full':full,'relax':rel,'ndecoy':sum(r['exact'] for r in rel)}

def main():
    seenfam=set()
    while True:
        rows=[]
        for path in glob.glob('cmT*.log')+glob.glob('g52*.log')+glob.glob('tgD*.log')+glob.glob('ifC*.log')+glob.glob('inT*.log')+glob.glob('cmU*.log')+glob.glob('g53*.log')+glob.glob('tgE*.log')+glob.glob('ifD*.log')+glob.glob('inU*.log')+glob.glob('cmV*.log')+glob.glob('g54*.log')+glob.glob('tgF*.log')+glob.glob('ifE*.log')+glob.glob('inV*.log')+glob.glob('cmW*.log')+glob.glob('g55*.log')+glob.glob('tgG*.log')+glob.glob('ifF*.log')+glob.glob('inX*.log')+glob.glob('g56*.log')+glob.glob('tgH*.log')+glob.glob('ifG*.log')+glob.glob('inY*.log')+glob.glob('mxH*.log'):
            rows += parse_file(path)
        new=[]
        for lane,tag,conds,hits in rows:
            for h in hits:
                key=lane+'|'+tag+'|'+repr(conds)+'|'+repr(h)
                if key not in DONE and int(hashlib.md5(key.encode()).hexdigest()[:4],16)%NSHARDS==SHARD:new.append((key,lane,tag,conds,h))
        if new:
            print('queue',len(new),flush=True)
        for key,lane,tag,conds,h in new:
            n=6 if lane=='in' or tag.endswith('-n6') else 5
            seed=1000+int(hashlib.md5(key.encode()).hexdigest()[:6],16)%20000
            res=vals_for(conds,n,h,lane,seed)
            rec={'key':key,'lane':lane,'tag':tag,'conds':conds,'hit':h,'res':res,'time':time.time()}
            with open(OUT,'a') as f:f.write(json.dumps(rec)+'\n')
            DONE.add(key)
            print('done',tag,h,'full',res.get('nfull'),'decoy',res.get('ndecoy'),flush=True)
        time.sleep(45)

if __name__=='__main__':main()
