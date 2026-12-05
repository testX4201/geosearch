# chain scan in adjacent-product cyclic family (AB*BC=CD*DA, non-classical).
# KEY FILTER: only log hits machine-floor in adjmet family AND failing in generic cyclic — artifacts die in-scan.
import numpy as np, random, time
import warnings; warnings.filterwarnings('ignore')

def gen_family(n,seed,mode):
    r=np.random.RandomState(seed);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        if mode=='adj':
            for it in range(60):
                dd=2*np.pi-a-b-cc
                if dd<0.2: break
                f=np.sin(a/2)*np.sin(b/2)-np.sin(cc/2)*np.sin(dd/2)
                df=+np.sin(dd/2)*0.5*np.sin(cc/2)*0 + 0  # numeric diff instead
                h=1e-9
                dd2=2*np.pi-a-b-(cc+h)
                f2=np.sin(a/2)*np.sin(b/2)-np.sin((cc+h)/2)*np.sin(dd2/2)
                df=(f2-f)/h
                if abs(df)<1e-9: break
                cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4 or cc>5.5: continue
        th=0;pts=[];mids=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            mids.append(np.array([np.cos(th+arc/2),np.sin(th+arc/2)]))
            th+=arc
        # verify convex order
        quads.append((np.array(pts),mids))
    return quads

def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-11: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
def second_circ(X,V):
    u=V-X;uu=np.dot(u,u)
    if uu<1e-12: return None
    return X+(np.dot(X,X)-1)/uu*u
def foot(X,A,B):
    v=B-A;vv=np.dot(v,v)
    if vv<1e-12: return None
    return A+np.dot(X-A,v)/vv*v
def coldev(A,B,C):
    v=B-A;n=np.linalg.norm(v)
    if n<1e-9: return 9
    return abs(np.cross(v,C-A))/n
def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def ccdev(W1,W2,W3,W4):
    a1=angat(W1,W2,W3);a2=angat(W1,W4,W3)
    if a1>=9 or a2>=9: return 9
    return min(abs(a1-a2),abs(a1+a2-np.pi))
def build_seeds(P,mids):
    A,B,C,D=P
    E=lineX(A,C,B,D)
    if E is None: return None
    if abs(np.linalg.det(np.array([A,C])))<1e-9: return None
    try:
        Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
        Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    except: return None
    if np.linalg.norm(Tac)>40 or np.linalg.norm(Tbd)>40: return None
    return [A,B,C,D,E,np.zeros(2),Tac,Tbd]+list(mids)
def eval_chain(chain,seeds):
    objs=list(seeds)
    for op in chain:
        try:
            if op[0]=='lx': p=lineX(objs[op[1]],objs[op[2]],objs[op[3]],objs[op[4]])
            elif op[0]=='secX': p=second_circ(objs[op[1]],objs[op[2]])
            elif op[0]=='mid': p=(objs[op[1]]+objs[op[2]])/2
            elif op[0]=='foot': p=foot(objs[op[1]],objs[op[2]],objs[op[3]])
            if p is None or not np.all(np.isfinite(p)) or np.linalg.norm(p)>60: return None
            objs.append(p)
        except Exception: return None
    return objs

random.seed(11)
adjq=[build_seeds(P,m) for P,m in gen_family(14,5,'adj')]
adjq=[s for s in adjq if s]
genq=[build_seeds(P,m) for P,m in gen_family(14,55,'gen')]
genq=[s for s in genq if s]
print('instances',len(adjq),len(genq),flush=True)

def testhit(chain):
    # evaluate in both families, return (maxdev_adj, maxdev_gen) for best incidence
    res={}
    for fam,ss in (('adj',adjq),('gen',genq)):
        coll=[];cc=[]
        ok=True
        for seeds in ss:
            objs=eval_chain(chain,seeds)
            if objs is None or len(objs)<16: ok=False;break
            tail=objs[-4:]
            # degeneracy: objects must be pairwise distinct
            mind=min(np.linalg.norm(tail[i]-tail[j]) for i in range(4) for j in range(i+1,4))
            if mind<0.02: ok=False;break
            best_c=min(coldev(tail[i],tail[j],tail[k]) for i,j,k in [(0,1,2),(0,1,3),(0,2,3),(1,2,3)])
            coll.append(best_c)
            cc.append(ccdev(*tail))
        if not ok: return None
        res[fam]=(max(coll),max(cc))
    return res

t0=time.time();nh=0;nt=0
f=open('chainadj_hits.log','a')
out=open('chainadj_out.log','a')
while time.time()-t0<3300:
    nt+=1
    depth=random.choice([3,4,5])
    chain=[]
    for d in range(depth):
        op=random.choice(['lx','secX','mid','foot'])
        maxidx=11+d
        if op=='lx':
            idx=random.sample(range(maxidx+1),4)
            chain.append(('lx',)+tuple(idx))
        elif op=='secX':
            i=random.randint(0,maxidx);v=random.randint(0,3)
            chain.append(('secX',i,v))
        elif op=='mid':
            i,j=random.sample(range(maxidx+1),2)
            chain.append(('mid',i,j))
        else:
            p=random.randint(0,maxidx);a,b=random.sample(range(maxidx+1),2)
            chain.append(('foot',p,a,b))
    r=testhit(chain)
    if r is None: continue
    ma,mg=r['adj'],r['gen']
    # adjmet-specific: machine floor in adj, clearly failing in generic
    for kind,ai,gi in (('coll',ma[0],mg[0]),('ccyc',ma[1],mg[1])):
        if ai<1e-9 and gi>1e-3:
            nh+=1
            f.write(f'{kind} {chain}\n');f.flush()
            print('HIT',kind,chain,'adjdev',ai,'gendev',gi,flush=True)
    if nt%2000==0:
        print('progress',nt,'hits',nh,'%.0fs'%(time.time()-t0),flush=True)
        out.write(f'{nt} {nh}\n');out.flush()
print('DONE',nt,nh,flush=True)
