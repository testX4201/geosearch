"""Continuous lane-aware validation of simple vertex hits from miner logs."""
import ast,glob,hashlib,json,os,re,sys,time,traceback
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
import lanevalidate
from poly_triager import target_res

PRIO={'vconcyc4':0,'vcoll':1,'concyc':2,'linecoin':3,'pencil':4,'mid':5,'vareasum':6,'vptol':7,'vprod3':8,'vprod':9,'vsum':10,'varea':11,'veq':12,'vperp':13,'on':14,'perp':15,'para':16,'coll3':17,'vang':90,'vpara':91}
DONE=set()
OUT='validation_results.jsonl'
if os.path.exists(OUT):
    for line in open(OUT):
        try:
            r=json.loads(line);DONE.add(r['key'])
        except Exception:pass

def parse_file(path):
    rows=[]
    try:lines=open(path).read().splitlines()
    except:return rows
    base=os.path.basename(path)
    lane='tg' if base.startswith('tg') else ('in' if base.startswith(('if','in')) else 'g')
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
        if simple:rows.append((lane,tag,conds,simple[:2]))
        i=j
    return rows

def vals_for(conds,n,h,lane,seed):
    solve=lanevalidate.solver_for(lane)
    try:
        inst=solve(conds,seed=seed,batch=768,need=5) if lane=='in' else solve(conds,n,seed=seed,batch=768,need=5)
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
                z=solve(sub,seed=sd,batch=512,need=2) if lane=='in' else solve(sub,n,seed=sd,batch=512,need=2)
                vals += [float(target_res(P,h)) for P in z[:2] if target_res(P,h)<100]
            except Exception:pass
            if len(vals)>=3:break
        rel.append({'cond':repr(c),'vals':vals,'exact':bool(vals) and max(vals)<1e-8})
    return {'nfull':len(inst),'full':full,'relax':rel,'ndecoy':sum(r['exact'] for r in rel)}

def main():
    seenfam=set()
    while True:
        rows=[]
        for path in glob.glob('cmF*.log')+glob.glob('g38*.log')+glob.glob('tgP*.log')+glob.glob('ifO*.log')+glob.glob('inP*.log'):
            rows += parse_file(path)
        new=[]
        for lane,tag,conds,hits in rows:
            for h in hits:
                key=lane+'|'+tag+'|'+repr(h)
                if key not in DONE:new.append((key,lane,tag,conds,h))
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
