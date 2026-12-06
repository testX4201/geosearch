import numpy as np, pickle, time
from itertools import combinations
from tangential_scan import build_seeds, circle3, lineX

t0=time.time()
rng=np.random.RandomState(42)
quadlist=[]
while len(quadlist)<25:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.35 or max(gaps)>3.6: continue
    seeds=build_seeds(angs)
    if seeds is not None: quadlist.append(seeds)
print('built',len(quadlist),'tangential quads')
names=['A','B','C','D','I','K','L','M','N','E','F','P','Q']
arr={nm:np.array([s[nm] for s in quadlist]) for nm in names}
nq=len(quadlist)

def collv_batch(X1,X2,X3):
    v1=X2-X1;v2=X3-X1
    num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
    den=np.linalg.norm(v1,axis=1)*np.linalg.norm(v2,axis=1)
    return num/np.maximum(den,1e-12)
def circ_batch(X1,X2,X3):
    A,B,C=X1,X2,X3
    d=2*(A[:,0]*(B[:,1]-C[:,1])+B[:,0]*(C[:,1]-A[:,1])+C[:,0]*(A[:,1]-B[:,1]))
    dm=np.where(np.abs(d)<1e-13,1e-13,d)
    a2=(A*A).sum(1);b2=(B*B).sum(1);c2=(C*C).sum(1)
    ux=(a2*(B[:,1]-C[:,1])+b2*(C[:,1]-A[:,1])+c2*(A[:,1]-B[:,1]))/dm
    uy=(a2*(C[:,0]-B[:,0])+b2*(A[:,0]-C[:,0])+c2*(B[:,0]-A[:,0]))/dm
    cc=np.stack([ux,uy],1)
    r=np.linalg.norm(A-cc,axis=1)
    return cc,r,np.abs(d)>1e-11

# PHASE 1: seed-level concyc quads (cross-world: at least one of Q/E/F/P and one of I/K/L/M/N)
hits=[]
polarw={'I','K','L','M','N'}
miqw={'Q','E','F','P'}
for q4 in combinations(names,4):
    nw=set(q4)
    if not (nw & polarw) or not (nw & miqw): continue
    X=[arr[nm] for nm in q4]
    cc,r,msk=circ_batch(X[0],X[1],X[2])
    if msk.sum()<nq*0.9: continue
    dev=np.abs(np.linalg.norm(X[3]-cc,axis=1)-r)[msk]
    frac=(dev<1e-9).mean()
    if frac>0.95:
        hits.append(('concyc',q4,float(dev.max())))
for q3 in combinations(names,3):
    nw=set(q3)
    if not (nw & polarw) or not (nw & miqw): continue
    dev=collv_batch(arr[q3[0]],arr[q3[1]],arr[q3[2]])
    frac=(dev<1e-9).mean()
    if frac>0.95:
        hits.append(('coll',q3,float(dev.max())))
print('seed-level cross-world hits:',len(hits))
for h in hits: print('  ',h)

# PHASE 2: depth-1 objects: intersections of connector lines
# connectors: lines through pairs involving at least one of Q,I (the coupling hubs)
# intersect them with the 4 side lines and diagonals and touchpoint chords
conn=[]
hubpairs=[]
for x in ['Q','I','P','E','F']:
    for y in names:
        if y!=x: hubpairs.append((x,y))
# lines defined by pairs; intersect line(x,y) with line(z,w) where pairs disjoint-ish
# keep object count moderate: intersect each connector with sides/diagonals only
sidepairs=[('A','B'),('B','C'),('C','D'),('D','A'),('A','C'),('B','D'),('K','M'),('L','N'),('K','L'),('M','N'),('K','N'),('L','M')]
d2={}
for x,y in hubpairs:
    for z,w in sidepairs:
        nm='%s%s_%s%s'%(x,y,z,w)
        pts=[]
        ok=True
        for s in quadlist:
            pt=lineX(s[x],s[y],s[z],s[w])
            if pt is None: ok=False;break
            pts.append(pt)
        if ok:
            a=np.array(pts)
            if np.all(np.isfinite(a)) and np.abs(a).max()<1e4:
                # exclude objects coinciding with any seed (construction-collapse artifacts)
                coincide=False
                for sn in names:
                    sa=np.array([s[sn] for s in quadlist])
                    if np.abs(a-sa).max()<1e-9: coincide=True;break
                if not coincide:
                    d2[nm]=a
print('depth1 connector objects:',len(d2))
# line-coincidence map: for each connector pair, which seeds lie exactly on that line across quads
def seeds_on_line(x,y):
    res=set()
    X1=np.array([s[x] for s in quadlist]);X2=np.array([s[y] for s in quadlist])
    v1=X2-X1
    n1=np.linalg.norm(v1,axis=1)
    for sn in names:
        X3=np.array([s[sn] for s in quadlist])
        v2=X3-X1
        num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
        den=n1*np.linalg.norm(v2,axis=1)
        dev=num/np.maximum(den,1e-12)
        if (dev<1e-9).mean()>0.95: res.add(sn)
    return res
connlines={}
for x,y in hubpairs:
    connlines[(x,y)]=seeds_on_line(x,y)
sidelns={}
for z,w in sidepairs:
    sidelns[(z,w)]=seeds_on_line(z,w)
def artifact_line(tri,x):
    # x is d1 object xy_zw; check if both seeds of tri lie on one of its defining lines
    pair1,pair2=x.split('_')
    seeds_in_tri=[t for t in tri if t in seednames]
    if len(seeds_in_tri)<2: return False
    for pair,mp in ((pair1,connlines),(pair2,sidelns)):
        key=(pair[0],pair[1])
        if key in mp:
            on=mp[key]
            if all(s in on for s in seeds_in_tri): return True
    return False
alld=dict(arr);alld.update(d2)
names2=list(alld.keys())
# scan: triples = 2 seeds + 1 depth-1 object (cross-world), and 1 seed + 2 d1
hits2=[]
seednames=names
d1names=[x for x in names2 if '_' in x]
def definitional3(tri):
    for x in tri:
        if '_' in x:
            for pair in (x.split('_')[0],x.split('_')[1]):
                a,b=pair[0],pair[1]
                others=[y for y in tri if y!=x]
                if a in others and b in others: return True
    return False
def crossworld_ok(tri):
    refs=set()
    for x in tri:
        if '_' in x:
            for pair in (x.split('_')[0],x.split('_')[1]):
                refs.add(pair[0]);refs.add(pair[1])
        else: refs.add(x)
    return bool(refs&polarw) and bool(refs&miqw)
for s1,s2 in combinations(seednames,2):
    X1=alld[s1];X2=alld[s2]
    v1=X2-X1
    n1=np.linalg.norm(v1,axis=1)
    for x in d1names:
        tri=tuple(sorted([s1,s2,x]))
        if definitional3(tri): continue
        if not crossworld_ok(tri): continue
        if artifact_line(tri,x): continue
        X3=alld[x]
        v2=X3-X1
        num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
        den=n1*np.linalg.norm(v2,axis=1)
        dev=num/np.maximum(den,1e-12)
        frac=(dev<1e-9).mean()
        if frac>0.95:
            hits2.append((frac,tri,float(dev.max())))
for s1 in seednames:
    X1=alld[s1]
    for x,y in combinations(d1names,2):
        if x.split('_')[0]==y.split('_')[0]: continue
        tri=tuple(sorted([s1,x,y]))
        if definitional3(tri): continue
        if not crossworld_ok(tri): continue
        if artifact_line(tri,x) or artifact_line(tri,y): continue
        X2=alld[x];X3=alld[y]
        v1=X2-X1;v2=X3-X1
        n1=np.linalg.norm(v1,axis=1);n2=np.linalg.norm(v2,axis=1)
        num=np.abs(v1[:,0]*v2[:,1]-v1[:,1]*v2[:,0])
        dev=num/np.maximum(n1*n2,1e-12)
        frac=(dev<1e-9).mean()
        if frac>0.95:
            hits2.append((frac,tri,float(dev.max())))
print('scan pairs done')
seen=set();out=[]
for f,nm,mx in hits2:
    if nm in seen: continue
    seen.add(nm);out.append((f,nm,mx))
print('depth1 collinear hits:',len(out))
for f,nm,mx in sorted(out,key=lambda x:-x[0])[:20]:
    print('  ',round(f,2),' '.join(nm),'%.0e'%mx)
pickle.dump(out,open('tang2_hits.pkl','wb'))
print('elapsed',time.time()-t0)
