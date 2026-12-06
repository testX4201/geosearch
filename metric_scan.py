import numpy as np, itertools
from japan_scan import rand_cyclic
rng=np.random.RandomState(7)
quads=[]
while len(quads)<6:
    s=rand_cyclic(rng)
    if s is None: continue
    if any(np.linalg.norm(s[k])>1e2 for k in 'EFPQ'): continue
    quads.append(s)
print('quads:',len(quads),flush=True)
names=['A','B','C','D','E','F','P','Q','O','IA','IB','IC','ID','HA','HB','HC','HD']
pairs=list(itertools.combinations(names,2))
# ratio scan: |l1|/|l2| constant across quads — strong metric signature
out=open('metric_hits.txt','w')
nh=0
done=0
for l1,l2 in itertools.combinations(pairs,2):
    done+=1
    if done%3000==0: print(done,flush=True)
    if set(l1)&set(l2): continue
    ratios=[]
    ok=True
    for s in quads:
        d1=np.linalg.norm(s[l1[0]]-s[l1[1]])
        d2=np.linalg.norm(s[l2[0]]-s[l2[1]])
        if d2<1e-9: ok=False;break
        ratios.append(d1/d2)
    if not ok: continue
    m=np.mean(ratios)
    if m<1e-9: continue
    if max(ratios)/min(ratios)-1<1e-9 and abs(m-1)>1e-6 and abs(m-2)>1e-6 and abs(m-0.5)>1e-6 and abs(m-np.sqrt(2))>1e-5 and abs(m-1/np.sqrt(2))>1e-5:
        out.write(f'RATIO |{l1}|/|{l2}| = {m:.8f} spread {max(ratios)/min(ratios)-1:.1e}\n');nh+=1
    elif max(ratios)/min(ratios)-1<1e-9:
        out.write(f'RATIO-simple |{l1}|/|{l2}| = {m:.8f}\n')
print('ratio hits:',nh,flush=True)
# product/power scan: |l1|*|l2| constant — power-of-point signatures
nh2=0;done=0
for l1,l2 in itertools.combinations(pairs,2):
    done+=1
    if done%3000==0: print('p',done,flush=True)
    if set(l1)&set(l2): continue
    prods=[]
    ok=True
    for s in quads:
        d1=np.linalg.norm(s[l1[0]]-s[l1[1]])
        d2=np.linalg.norm(s[l2[0]]-s[l2[1]])
        prods.append(d1*d2)
    m=np.mean(prods)
    if m<1e-9: continue
    if max(prods)/min(prods)-1<1e-9:
        out.write(f'PROD |{l1}|*|{l2}| = {m:.8f} spread {max(prods)/min(prods)-1:.1e}\n');nh2+=1
print('prod hits:',nh2,flush=True)
out.close()
