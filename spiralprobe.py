import numpy as np
src=open('backward_scan.py').read().split('t0=time.time()')[0]
exec(src)
rng=np.random.RandomState(7)
quads=randquads(rng,6)
def spiral_map(Q,P1,P2,X):
    # similarity centered at Q mapping P1->P2' hmm: map taking A->D: complex arithmetic
    # representation: z -> q + s*(z-q) with complex s; find s from A->D then apply to X, compare with target
    def c(p): return complex(p[0],p[1])
    q=c(Q)
    return q,c
for q in quads[:3]:
    A,B,C,D=q
    V=build(A,B,C,D)
    Q=V['Q']
    qc=complex(Q[0],Q[1])
    def cz(p): return complex(p[0],p[1])
    # spiral similarity center Q mapping A->D (supervisor: triangle QAB ~ QDC)
    s1=(cz(D)-qc)/(cz(A)-qc)
    # check it also maps B->C?
    imB=qc+s1*(cz(B)-qc)
    print('spiral A->D maps B to C? dev:',abs(imB-cz(C)))
    # map touchpoint T1
    T1=V['tPAB_P'];T2=V['tPCD_P']
    imT1=qc+s1*(cz(T1)-qc)
    print('  spiral image of T1 vs T2 dev:',abs(imT1-cz(T2)))
    # alternative mapping A->C? triangle QAB~QCD orientation?
    s2=(cz(C)-qc)/(cz(A)-qc)
    imB2=qc+s2*(cz(B)-qc)
    print('spiral A->C maps B to D? dev:',abs(imB2-cz(D)))
    imT1b=qc+s2*(cz(T1)-qc)
    print('  image of T1 under A->C spiral vs T2 dev:',abs(imT1b-cz(T2)))
    # does it map incircle center?
    i1=V['iPAB'];i2=V['iPCD']
    imi=qc+s1*(cz(i1)-qc)
    print('  spiral A->D: incenter iPAB -> iPCD dev:',abs(imi-cz(i2)))
    imi2=qc+s2*(cz(i1)-qc)
    print('  spiral A->C: incenter iPAB -> iPCD dev:',abs(imi2-cz(i2)))
    print()
