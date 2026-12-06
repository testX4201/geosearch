"""Round 4: tangent-circle TOUCHPOINTS + circle-circle tangency predicates."""
import numpy as np, pickle, time
from itertools import combinations
src=open('backward_scan3.py').read().split('# SCAN:')[0]
exec(src)
# rebuild with touchpoints
def build4(A,B,C,D):
    V=build(A,B,C,D)
    P=V['P']
    if P is None: return V
    lines={'AB':('A','B'),'BC':('B','C'),'CD':('C','D'),'DA':('D','A'),'AC':('A','C'),'BD':('B','D')}
    lkeys=list(lines)
    circs={}
    for i,(l1) in enumerate(lkeys):
        for l2 in lkeys[i+1:]:
            x1,y1=lines[l1];x2,y2=lines[l2]
            sols=tangent_circles_through(P,V[x1],V[y1],V[x2],V[y2])
            d1=V[y1]-V[x1]
            n1=np.linalg.norm(d1)
            if n1>1e-12 and len(sols)>=2:
                sols=sorted(sols,key=lambda cr:(cr[0]@d1)/n1)
            for si,(c,r) in enumerate(sols[:2]):
                nm='tc%s%s_%d'%(l1,l2,si)
                V[nm]=c
                circs[nm]=(c,r)
                # touchpoints: foot of center onto each line
                f1=foot(c,V[x1],V[y1]);f2=foot(c,V[x2],V[y2])
                if f1 is not None: V[nm+'t1']=f1
                if f2 is not None: V[nm+'t2']=f2
    V['_circs']=circs
    return V
t0=time.time()
rng=np.random.RandomState(7)
NQ=20
quads=randquads(rng,NQ)
Vs=[build4(*q) for q in quads]
keys=[k for k in Vs[0] if not k.startswith('_') and all(k in V and V[k] is not None and np.all(np.isfinite(V[k])) for V in Vs)]
print('objects:',len(keys))
arr={k:np.array([V[k] for V in Vs]) for k in keys}
kk=sorted(keys)
n=len(kk)
A=np.array([arr[k] for k in kk])
def worldof(k):
    if k.startswith('tc') and k.endswith(('t1','t2')): return 'touch'
    if k.startswith('tc'): return 'tcc'
    if k in ('Q','E','F','P','O'): return 'proj'
    if k.startswith('i') or k.startswith('t'): return 'inc'
    return 'seed'
# TANGENCY predicate scan: circle pairs tangent across all quads
print('tangency scan...')
# collect circles: incircles of 8 subtris + tangent circles + circumcircle
def circof(V,tn):
    ic=V.get('i'+tn)
    if ic is None: return None
    # radius = dist to touchpoint
    for k in V:
        if k.startswith('t'+tn+'_'):
            return ic,np.linalg.norm(ic-V[k])
    return None
tris=['PAB','PCD','PBC','PDA','EBC','EAD','FAB','FCD']
thits=[]
# gather aligned circle list
circlist={}
for tn in tris:
    arr_c=[];arr_r=[];ok=True
    for V in Vs:
        co=circof(V,tn)
        if co is None: ok=False;break
        arr_c.append(co[0]);arr_r.append(co[1])
    if ok: circlist['inc_'+tn]=(np.array(arr_c),np.array(arr_r))
for k in keys:
    if k.startswith('tc') and not k.endswith(('t1','t2')):
        arr_c=[];arr_r=[];ok=True
        for V in Vs:
            if '_circs' not in V or k not in V['_circs']: ok=False;break
            c,r=V['_circs'][k]
            arr_c.append(c);arr_r.append(r)
        if ok: circlist[k]=(np.array(arr_c),np.array(arr_r))
# circumcircle: center O radius 1
circlist['Omega']=(np.array([np.array([0.0,0.0])]*len(Vs)),np.ones(len(Vs)))
cnames=list(circlist)
for i in range(len(cnames)):
    for j in range(i+1,len(cnames)):
        c1,r1=circlist[cnames[i]];c2,r2=circlist[cnames[j]]
        d=np.linalg.norm(c1-c2,axis=1)
        dev_ext=np.abs(d-(r1+r2))/np.maximum(r1+r2,1e-9)
        dev_int=np.abs(d-np.abs(r1-r2))/np.maximum(np.abs(r1-r2),1e-9)
        fe=(dev_ext<1e-8).mean();fi=(dev_int<1e-8).mean()
        if fe>0.95: thits.append(('ext-tangent',cnames[i],cnames[j],float(fe),float(dev_ext.max())))
        if fi>0.95: thits.append(('int-tangent',cnames[i],cnames[j],float(fi),float(dev_int.max())))
print('tangency hits:',len(thits))
for h in thits: print('  ',h)
pickle.dump(thits,open('bw4_tangency.pkl','wb'))
print('elapsed',time.time()-t0)
