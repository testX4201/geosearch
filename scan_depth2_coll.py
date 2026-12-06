import numpy as np, pickle, time, sys
src=open('scan_depth2.py').read().split('def main()')[0]
exec(src)
t0=time.time()
rng=np.random.RandomState(1)
NQUAD=40
quads=randquads(rng,NQUAD)
Vs=[]
sidepairs=[('A','B'),('B','C'),('C','D'),('D','A'),('A','C'),('B','D')]
for q in quads:
    V=build(*q)
    d2={}
    for ik in ['Ia','Ib','Ic','Id']:
        for hk in ['Ha','Hb','Hc','Hd']:
            for si,(x,y) in enumerate(sidepairs):
                nm='%s%s_s%d'%(ik,hk,si)
                pt=lineX(V[ik],V[hk],V[x],V[y])
                d2[nm]=pt
    # additional depth-2: intersections of incenter-incenter lines with ortho-ortho lines
    for i1,i2 in [('Ia','Ib'),('Ic','Id'),('Ia','Ic'),('Ib','Id'),('Ia','Id'),('Ib','Ic')]:
        for h1,h2 in [('Ha','Hb'),('Hc','Hd'),('Ha','Hc'),('Hb','Hd'),('Ha','Hd'),('Hb','Hc')]:
            nm='%s%s_%s%s'%(i1,i2,h1,h2)
            pt=lineX(V[i1],V[i2],V[h1],V[h2])
            d2[nm]=pt
    Vs.append((V,d2))
keys2=[k for k in Vs[0][1] if all(k in v[1] and v[1][k] is not None for v in Vs)]
base=['A','B','C','D','E','F','P','Q','O','Ia','Ib','Ic','Id','Ha','Hb','Hc','Hd']
allobj=base+keys2
def getpt(i,k):
    V,d2=Vs[i]
    return V[k] if k in V else d2.get(k)
valid=[]
for k in allobj:
    arr=[];ok=True
    for i in range(len(Vs)):
        p=getpt(i,k)
        if p is None or (isinstance(p,np.ndarray) and np.isnan(p).any()): ok=False;break
        arr.append(p)
    if ok: valid.append((k,np.array(arr)))
print('valid objects:',len(valid),'depth2:',len(keys2))
arr=np.array([a for k,a in valid])
nms=[k for k,a in valid]
n=len(nms)
incs={'Ia','Ib','Ic','Id'}
orthw={'Ha','Hb','Hc','Hd','E','F','P','Q','O'}
keyset=set(keys2)
iskey=np.array([x in keyset for x in nms])
isinc=np.array([x in incs for x in nms])
isorth=np.array([x in orthw for x in nms])
# scan collinear triples: all triples but require cross-world + depth2
hits=[]
# vectorized: for each pair, compute line, test all third points
for i in range(n):
    for j in range(i+1,n):
        v1=arr[j]-arr[i]  # (nq,2)
        # cross products with all k: |cross(v1, arr[k]-arr[i])| / (|v1||v2|)
        hits_pair=[]
        dy=arr[:,:,1].T-arr[i][:,1][:,None]
        dx=arr[:,:,0].T-arr[i][:,0][:,None]
        num=np.abs(v1[:,0,None]*dy - v1[:,1,None]*dx)
        # num shape: (nq, n)
        den=np.linalg.norm(v1,axis=1)[:,None]*np.linalg.norm(arr-arr[i][None,:,:],axis=2).T
        dev=num/np.maximum(den,1e-12)
        frac=(dev<1e-9).mean(0)
        for k in np.where(frac>0.95)[0]:
            if k in (i,j): continue
            names=sorted([nms[i],nms[j],nms[k]])
            if not any(x in incs for x in names): continue
            if not any(x in keyset for x in names): continue
            # exclude definitional: depth2 point defined on line of the other two
            definitional=False
            for x in names:
                if x in keyset:
                    others=[y for y in names if y!=x]
                    if '_s' in x:
                        pair=x.split('_')[0]
                        a,b=pair[:2],pair[2:]
                        if a in others and b in others: definitional=True;break
                    elif len(x)==8 and '_' in x:
                        p1,p2=x.split('_')
                        for pp in (p1,p2):
                            a,b=pp[:2],pp[2:]
                            if a in others and b in others: definitional=True;break
            if definitional: continue
            # exclude two depth2 objects sharing the same defining cross-line
            d2n=[x for x in names if x in keyset]
            if len(d2n)>=2:
                def pref(x):
                    if '_s' in x: return x.split('_')[0]
                    return x
                if len({pref(x) for x in d2n})<len(d2n): continue
            hits.append((float(frac[k]),names,float(dev[:,k].max())))
print('done',time.time()-t0,'hits:',len(hits))
seen=set();out=[]
for f,nm,mx in hits:
    t=tuple(nm)
    if t in seen:continue
    seen.add(t);out.append((f,nm,mx))
print('unique:',len(out))
for f,nm,mx in sorted(out,key=lambda x:-x[0])[:30]:
    print(round(f,3),' '.join(nm),'%.0e'%mx)
pickle.dump(out,open('depth2_coll_hits.pkl','wb'))
