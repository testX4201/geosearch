# multi-stage construction chain scan: random chains of geometric operations in harmonic quads,
# terminal incidence/angle tests. fp64 CPU. Chains depth 3-5 over seed objects.
import numpy as np, itertools, warnings, random, time, pickle
warnings.filterwarnings('ignore')
def gen_harm(n,seed):
    r=np.random.RandomState(seed);quads=[]
    while len(quads)<n:
        a,b,c=r.rand(3)*4.0+0.7
        cc=c
        for it in range(60):
            dd=2*np.pi-a-b-cc
            f=np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(dd/2)
            df=np.sin(a/2)*0.5*np.cos(cc/2)+np.sin(b/2)*0.5*np.cos(dd/2)
            if abs(df)<1e-9: break
            cc-=f/df
        dd=2*np.pi-a-b-cc
        if dd<0.4 or cc<0.4: continue
        th=0;pts=[];mids=[]
        for arc in [a,b,cc,dd]:
            pts.append(np.array([np.cos(th),np.sin(th)]))
            mids.append(np.array([np.cos(th+arc/2),np.sin(th+arc/2)]))
            th+=arc
        quads.append((np.array(pts),mids))
    return quads
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    den=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(den)<1e-11: return None
    return np.array([((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/den,((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/den])
def second_circ(X,V):
    # second intersection of line XV with unit circle (V on it)
    u=V-X
    uu=np.dot(u,u)
    if uu<1e-12: return None
    t2=(np.dot(X,X)-1)/uu
    return X+t2*u
def foot(X,A,B):
    v=B-A
    vv=np.dot(v,v)
    if vv<1e-12: return None
    return A+np.dot(X-A,v)/vv*v
def coldev(A,B,C):
    v=B-A
    n=np.linalg.norm(v)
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
# chain = list of ops over a symbolic object table.
# ops: ('lx',p1,p2,p3,p4) intersection of lines p1p2,p3p4; ('sec',p1,p2) second circle intersection of line p1p2 hmm — need line through 2 pts, second intersect wrt the one on circle hmm — use ('secX',p1,v2) where v2 on circle; ('mid',p1,p2); ('foot',p,p1,p2)
# seed objects: A,B,C,D,E,O,Tac,Tbd,Mab,Mbc,Mcd,Mda (indices 0-11)
def build_seeds(P,mids):
    A,B,C,D=P
    E=lineX(A,C,B,D)
    if E is None: return None
    det=np.linalg.det(np.array([A,C]))
    if abs(det)<1e-9: return None
    Tac=np.linalg.solve(np.array([A,C]),np.ones(2))
    Tbd=np.linalg.solve(np.array([B,D]),np.ones(2))
    if np.linalg.norm(Tac)>40 or np.linalg.norm(Tbd)>40: return None
    return [A,B,C,D,E,np.zeros(2),Tac,Tbd]+list(mids)
SEEDN=['A','B','C','D','E','O','Tac','Tbd','Mab','Mbc','Mcd','Mda']
def eval_chain(chain,seeds):
    objs=list(seeds)
    for op in chain:
        try:
            if op[0]=='lx':
                p=lineX(objs[op[1]],objs[op[2]],objs[op[3]],objs[op[4]])
            elif op[0]=='secX':
                p=second_circ(objs[op[1]],objs[op[2]])
            elif op[0]=='mid':
                p=(objs[op[1]]+objs[op[2]]/2)
                p=(objs[op[1]]+objs[op[2]])/2
            elif op[0]=='foot':
                p=foot(objs[op[1]],objs[op[2]],objs[op[3]])
            if p is None or not np.all(np.isfinite(p)) or np.linalg.norm(p)>60: return None
            objs.append(p)
        except Exception:
            return None
    return objs
random.seed(43)
quads=gen_harm(18,5)
seedss=[build_seeds(P,m) for P,m in quads]
seedss=[s for s in seedss if s]
print('instances',len(seedss),flush=True)
t0=time.time()
tested=0;hits=0
out=open('chain5_hits.log','w',buffering=1)
NSEED=len(SEEDN)
for trial in range(120000):
    depth=random.choice([2,3,3,4])
    chain=[]
    nobj=NSEED
    for st in range(depth):
        op=random.choice(['lx','secX','mid','foot'])
        if op=='lx':
            ids=random.sample(range(nobj),4)
            chain.append(('lx',)+tuple(ids))
        elif op=='secX':
            # need second point roughly on circumcircle — restrict to vertices/arc midpoints hmm — approximate: allow any, second_circ assumes V on circle — skip misuse by requiring ids[1] in vertices
            i=random.randrange(nobj)
            v=random.choice([0,1,2,3])
            chain.append(('secX',i,v))
        elif op=='mid':
            ids=random.sample(range(nobj),2)
            chain.append(('mid',)+tuple(ids))
        else:
            ids=random.sample(range(nobj),3)
            chain.append(('foot',)+tuple(ids))
        nobj+=1
    # dependency/circle tracking: obj i (i>=NSEED) depends on the indices in its op
    deps={}
    circlemem=set([0,1,2,3,8,9,10,11])  # vertices + arc midpoints on circumcircle
    for st,op in enumerate(chain):
        oi=NSEED+st
        deps[oi]=set(op[1:])
        if op[0]=='secX': circlemem.add(oi)
    def uses(a,b):
        # does object a's construction transitively depend on b?
        seen=set();stack=[a]
        while stack:
            x=stack.pop()
            if x==b: return True
            if x in deps: stack.extend(deps[x])
        return False
    # terminal: last 3 objects collinear OR last object + 3 others concyc — test both cheaply
    idx_last=nobj-1
    # evaluate across instances
    allobs=[]
    for s in seedss:
        o=eval_chain(chain,s)
        if o is None: break
        allobs.append(o)
    else:
        tested+=1
        # degeneracy: for each constructed obj, test coincidence with any earlier obj across instances
        effcircle=set(circlemem)
        dup=set()
        for oi in range(NSEED,nobj):
            coinc=False
            for oj in list(range(NSEED))+sorted(circlemem):
                if oj==oi: continue
                ds=[np.linalg.norm(o[oi]-o[oj]) for o in allobs]
                if max(ds)<1e-9:
                    coinc=True;break
            if coinc:
                effcircle.add(oi);dup.add(oi)
        lt=nobj-1
        # collinearity of triples among the last 3 constructed + seeds sample
        cand=list(range(max(0,nobj-4),nobj))
        for t in itertools.combinations(cand,3):
            devs=[coldev(o[t[0]],o[t[1]],o[t[2]]) for o in allobs]
            dep_free=not any(uses(x,y) for x in t for y in t if x!=y)
            if any(x in dup for x in t): continue
            mind=min(np.linalg.norm(o[t[i]]-o[t[j]]) for o in allobs for i in range(3) for j in range(i+1,3))
            if max(devs)<1e-9 and dep_free and mind>0.02:
                hits+=1
                print('CHAINHIT coll',t,'chain',chain,flush=True)
                out.write('coll %s %s\n'%(t,chain))
        # concyc of quads among last 4
        if nobj>=4:
            cand4=list(range(max(0,nobj-5),nobj))
            for q in itertools.combinations(cand4,4):
                devs=[ccdev(o[q[0]],o[q[1]],o[q[2]],o[q[3]]) for o in allobs]
                ncirc=sum(1 for x in q if x in effcircle)
                dep_free=not any(uses(x,y) for x in q for y in q if x!=y)
                if any(x in dup for x in q): continue
                mind=min(np.linalg.norm(o[q[i]]-o[q[j]]) for o in allobs for i in range(4) for j in range(i+1,4))
                if max(devs)<1e-9 and ncirc<=2 and dep_free and mind>0.02:
                    hits+=1
                    print('CHAINHIT ccyc',q,'chain',chain,flush=True)
                    out.write('ccyc %s %s\n'%(q,chain))
    if trial%500==499:
        print('progress',trial,'tested',tested,'hits',hits,'time','%.0f'%(time.time()-t0),flush=True)
print('DONE tested',tested,'hits',hits,'time','%.0f'%(time.time()-t0),flush=True)
