"""Mine gpu_deep hits: semantic triviality filters + fp64 verification."""
import pickle,re,sys
sys.path.insert(0,'/tmp')
from collections import Counter
from deep_verify import verify_hit,concur_trivial,objects_degenerate,coll_forced

allres=pickle.load(open('/tmp/gpu_deep_hits.pkl','rb'))
cnt=Counter()
for r in allres:
    key=(r[1],tuple(sorted(r[3])))
    cnt[key]+=1

def name_trivial(sig):
    # object constructed from another in tuple
    for i,nm in enumerate(sig):
        for j,nm2 in enumerate(sig):
            if i!=j and len(nm2)<=3 and re.search(r'(?<![A-Za-z0-9])'+re.escape(nm2)+r'(?![A-Za-z0-9])',nm):
                return True
    return False

def degenerate_names(sig):
    # pr(X,tg(X,...)) type: projection of point onto line through it — crude pattern scan
    for nm in sig:
        m=re.match(r'^pr\(([A-D]),tg\(\1,',nm)
        if m:return True
        m=re.match(r'^pr\(([A-D]),tang\1\)$',nm)
        if m:return True
    return False

items=sorted(cnt.items(),key=lambda kc:-kc[1])
out=[]
checked=0
import time
T0=time.time()
for k,c in items:
    kind,sig=k
    if all(len(x)==1 for x in sig):continue
    if name_trivial(sig) or degenerate_names(sig):continue
    checked+=1
    if time.time()-T0>500:break
    try:
        worst,fails=verify_hit(kind,sig,ntrials=40)
    except Exception:
        continue
    if worst is None or worst>=1e-8:continue
    # semantic triviality
    if kind=='concur' and concur_trivial(sig):continue
    if kind in('coll','concyc') and objects_degenerate(sig):continue
    if kind=='coll' and coll_forced(sig):continue
    if kind=='coll':
        # numeric: does any point coincide with construction-forced collinearity — skip deep analysis; flag mids
        pass
    out.append((kind,sig,worst,c))
    print('CAND err=%.1e freq=%d %s %s'%(worst,c,kind,sig),flush=True)
print('checked',checked,'survivors',len(out),flush=True)
pickle.dump(out,open('/tmp/deep_survivors.pkl','wb'))
