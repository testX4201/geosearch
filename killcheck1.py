import numpy as np
src=open('backward_scan.py').read().split('t0=time.time()')[0]
exec(src)
rng=np.random.RandomState(7)
quads=randquads(rng,20)
def circdev4(P1,P2,P3,P4):
    cc=ccen(P1,P2,P3)
    if cc is None: return 999.
    r=np.linalg.norm(P1-cc)
    return abs(np.linalg.norm(P4-cc)-r)
worst=0
for q in quads:
    A,B,C,D=q
    V=build(A,B,C,D)
    d=circdev4(V['E'],V['Q'],V['tPAB_P'],V['tPCD_P'])
    worst=max(worst,d)
print('fp64 20-quad worst (E,Q,tPAB_P,tPCD_P):',worst)
worst2=0
for q in quads:
    A,B,C,D=q
    V=build(A,B,C,D)
    d=circdev4(V['F'],V['Q'],V['tPBC_P'],V['tPDA_P'])
    worst2=max(worst2,d)
print('fp64 worst (F,Q,tPBC_P,tPDA_P):',worst2)
# non-cyclic kill: general quads
def build_general(q):
    A,B,C,D=q
    return build(A,B,C,D)
worstg=0
rng2=np.random.RandomState(3)
ng=0
for i in range(200):
    q=(rng2.rand(4,2)*2-1)
    # need convex-ish; just try
    try:
        V=build_general([np.array(p) for p in q])
    except Exception:
        continue
    if any(V[k] is None for k in ['E','Q','tPAB_P','tPCD_P']): continue
    if any(not np.all(np.isfinite(V[k])) for k in ['E','Q','tPAB_P','tPCD_P']): continue
    d=circdev4(V['E'],V['Q'],V['tPAB_P'],V['tPCD_P'])
    worstg=max(worstg,d);ng+=1
    if ng>=12: break
print('general-quad worst (should be LARGE if cyclic-essential):',worstg,'n=',ng)
