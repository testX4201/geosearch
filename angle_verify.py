import numpy as np,re,sys
sys.path.insert(0,'/tmp')
from ortho_verify import eval_pt,LN

def conn_dir(pair,P):
    a=eval_pt(pair[0],P);b=eval_pt(pair[1],P)
    if any(np.isnan(x).any() for x in(a,b)):return None
    return b-a

def test_perp(p1,p2,ntrials=60):
    rng=np.random.default_rng(7)
    wo=0.0;wg=0.0
    for t in range(ntrials):
        aa,cc,bb,dd=rng.random(4)*2+0.3
        P=np.array([[aa,0],[0,bb],[-cc,0],[0,-dd]])
        u=conn_dir(p1,P);v=conn_dir(p2,P)
        if u is not None and v is not None and np.linalg.norm(u)>1e-9 and np.linalg.norm(v)>1e-9:
            wo=max(wo,abs(u@v)/(np.linalg.norm(u)*np.linalg.norm(v)))
        G=rng.random((4,2))*3
        u2=conn_dir(p1,G);v2=conn_dir(p2,G)
        if u2 is not None and v2 is not None and np.linalg.norm(u2)>1e-9 and np.linalg.norm(v2)>1e-9:
            wg=max(wg,abs(u2@v2)/(np.linalg.norm(u2)*np.linalg.norm(v2)))
    return wo,wg

def test_para(p1,p2,ntrials=60):
    rng=np.random.default_rng(7)
    wo=0.0;wg=0.0
    for t in range(ntrials):
        aa,cc,bb,dd=rng.random(4)*2+0.3
        P=np.array([[aa,0],[0,bb],[-cc,0],[0,-dd]])
        u=conn_dir(p1,P);v=conn_dir(p2,P)
        if u is not None and v is not None and np.linalg.norm(u)>1e-9 and np.linalg.norm(v)>1e-9:
            wo=max(wo,abs(u[0]*v[1]-u[1]*v[0])/(np.linalg.norm(u)*np.linalg.norm(v)))
        G=rng.random((4,2))*3
        u2=conn_dir(p1,G);v2=conn_dir(p2,G)
        if u2 is not None and v2 is not None and np.linalg.norm(u2)>1e-9 and np.linalg.norm(v2)>1e-9:
            wg=max(wg,abs(u2[0]*v2[1]-u2[1]*v2[0])/(np.linalg.norm(u2)*np.linalg.norm(v2)))
    return wo,wg

if __name__=='__main__':
    cands=[
        ('perp',('pr(A,CD)','pr(C,AB)'),('pr(B,CD)','pr(D,AB)')),
        ('perp',('A','ccen(DAB)'),('pr(C,AB)','pr(C,DA)')),
        ('perp',('C','pr(A,CD)'),('ortho(BCD)','rfl(B,CD)')),
        ('perp',('centr(BCD)','centr(CDA)'),('ortho(ABC)','rfl(C,AB)')),
        ('perp',('mid(DA)','ccen(DAB)'),('X(BCxDA)','pr(B,DA)')),
    ]
    for kind,p1,p2 in cands:
        try:
            if kind=='perp':wo,wg=test_perp(p1,p2)
            else:wo,wg=test_para(p1,p2)
            print('%s ortho-err %.2e general-err %.2e %s x %s'%(kind,wo,wg,p1,p2))
        except Exception as e:
            print('fail',p1,p2,e)
