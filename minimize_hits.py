"""Greedily minimize validated condition sets while preserving a hit.
This recovers nontrivial kernels hidden inside overconstrained random families."""
import json,os,sys,time,hashlib,traceback
import numpy as np
import lanevalidate
from poly_triager import target_res

OUT='minimal_kernels.jsonl'
DONE=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: DONE.add(json.loads(l)['key'])
        except Exception: pass

def exact_enough(conds,n,h,lane,seed,need=3):
    solve=lanevalidate.solver_for(lane)
    vals=[];tot=0
    for sd in (seed,seed+17,seed+31):
        try:
            inst=solve(conds,seed=sd,batch=448,need=need) if lane=='in' else solve(conds,n,seed=sd,batch=448,need=need)
        except Exception:
            continue
        for P in inst[:need]:
            try:
                r=float(target_res(P,h))
                if r<100: vals.append(r)
            except Exception: pass
        if len(vals)>=need: break
    if len(vals)<need:return False,vals
    return max(vals)<2e-7,vals

def minimize(conds,n,h,lane,seed):
    cur=list(conds);trace=[]
    changed=True
    while changed:
        changed=False
        for i,c in enumerate(list(cur)):
            if len(cur)<=2:break
            sub=[x for j,x in enumerate(cur) if j!=i]
            ok,vals=exact_enough(sub,n,h,lane,seed+11*i+len(cur),need=3)
            if ok:
                trace.append((repr(c),'drop',max(vals)))
                cur=sub;changed=True;break
            else:
                trace.append((repr(c),'keep',max(vals) if vals else None))
    # final stronger confirmation
    ok,vals=exact_enough(cur,n,h,lane,seed+991,need=4)
    return cur,trace,ok,vals

def score(row):
    if row.get('res',{}).get('ndecoy',0)<1:return (999,999,999)
    pr={'vconcyc4':0,'vcoll':0,'concyc':1,'coll3':1,'pencil':2,'linecoin':2,'mid':2,'vmid':3,'vareasum':3,'vptol':4,'vprod3':4,'vprod':5,'vsum':6,'on':5,'perp':7,'para':8,'vang':9,'vpara':9}
    return (0 if row.get('res',{}).get('ndecoy',0)==1 else 1,row.get('res',{}).get('ndecoy',9),pr.get(row['hit'][0],10))

def main():
    while True:
        rows=[];seen=set()
        if os.path.exists('validation_results.jsonl'):
            for l in open('validation_results.jsonl'):
                try:r=json.loads(l)
                except Exception:continue
                res=r.get('res',{})
                # use rows validated exact on enough full instances, including decoy rows
                if res.get('nfull',0)>=3 and res.get('full') and max(res['full'])<2e-7:
                    k=(r['lane'],r['tag'],repr(r['conds']),repr(r['hit']))
                    if k not in seen:seen.add(k);rows.append(r)
        rows.sort(key=score)
        work=[]
        for r in rows:
            key='|'.join([r['lane'],r['tag'],repr(r['conds']),repr(r['hit'])])
            if key not in DONE:work.append((key,r))
        if work:print('minqueue',len(work),flush=True)
        for key,r in work[:4]:
            lane=r['lane'];n=6 if lane=='in' or r['tag'].endswith('-n6') else 5
            seed=3000+int(hashlib.md5(key.encode()).hexdigest()[:6],16)%20000
            try:
                cur,tr,ok,vals=minimize(r['conds'],n,r['hit'],lane,seed)
                rec={'key':key,'lane':lane,'tag':r['tag'],'hit':r['hit'],'orig':r['conds'],'minimal':cur,'trace':tr,'finalok':ok,'finalvals':vals,'time':time.time()}
            except Exception:
                rec={'key':key,'lane':lane,'tag':r['tag'],'hit':r['hit'],'orig':r['conds'],'error':traceback.format_exc(limit=1),'time':time.time()}
            with open(OUT,'a') as f:f.write(json.dumps(rec)+'\n')
            DONE.add(key)
            print('mindone',r['tag'],r['hit'],'len',len(rec.get('minimal',[])),'ok',rec.get('finalok'),flush=True)
        time.sleep(60)

if __name__=='__main__':main()
