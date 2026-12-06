import numpy as np
from tangential_scan import build_seeds, lineX
rng=np.random.RandomState(42)
while True:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)>0.35 and max(gaps)<3.6: break
s=build_seeds(angs)
B,I,K=s['B'],s['I'],s['K']
cos=np.dot(B-K,I-K)/np.linalg.norm(B-K)/np.linalg.norm(I-K)
print('cos angle BKI:',cos)
E,L,M=s['E'],s['L'],s['M']
X=lineX(I,E,L,M)
cos2=np.dot(B-X,I-X)/np.linalg.norm(B-X)/np.linalg.norm(I-X)
print('cos angle BXI at IE_LM:',cos2)
