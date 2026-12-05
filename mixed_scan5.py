# mixed X/fixed grammar: one constraint X-angle = fixed quad angle, one X-angle = X-angle.
# generic cyclic quads, DA-1 gate, conclusions: concurrency with arcmids/notables (G3 shape).
exec(open('inversion.py').read().split("if __name__")[0])
import numpy as np, random, time

def angat(U,V,W):
    d1=U-V;d2=W-V
    n=np.linalg.norm(d1)*np.linalg.norm(d2)
    if n<1e-11: return 9
    return np.arccos(np.clip(np.dot(d1,d2)/n,-1,1))
def inside(X,pts):
    s=0
    for i in range(4):
        a=pts[i];b=pts[(i+1)%4]
        c=np.cross(b-a,X-a)
        if abs(c)<1e-9: return False
        s+=1 if c>0 else -1
    return abs(s)==4
def angV(pts,X,v,o):
    return angat(X,pts[v],pts[o])

# constraint types:
# ('xf', (v,o), (fv,fo1,fo2)): angle at v between X,o equals FIXED angle at fv between vertices fo1,fo2
# ('xx', (v,o),(w,p)): angle at v between X,o equals angle at w between X,p
def make_resid(pts,cfix,cxx):
    fv,fo1,fo2=cfix[1]
    fixed=angat(pts[fo1],pts[fv],pts[fo2])
    v,o=cfix[0]
    w1,o1=cxx[0];w2,o2=cxx[1]
    def resid(X):
        return np.array([
            angV(pts,X,v,o)-fixed,
            angV(pts,X,w1,o1)-angV(pts,X,w2,o2)
        ])
    return resid

def solve_sys(pts,resid,nstarts=20):
    rng=np.random.RandomState(0)
    M=np.mean(np.array(pts),0)
    xs=[]
    for t in range(nstarts):
        X=M+rng.rand(2)*1.0-0.5
        for it in range(50):
            r=resid(X)
            if max(abs(r))<1e-11: break
            J=np.zeros((2,2));h=1e-9
            for j,e in enumerate([np.array([h,0.0]),np.array([0.0,h])]):
                J[:,j]=(resid(X+e)-r)/h
            try: step=np.linalg.solve(J,r)
            except: break
            n=np.linalg.norm(step)
            if n>0.1: step*=0.1/n
            X=X-step
        if max(abs(resid(X)))<1e-9:
            if not any(np.linalg.norm(X-u)<1e-6 for u in xs): xs.append(X)
    return xs

def arcmids(pts):
    out={}
    for i,nm in enumerate(['AB','BC','CD','DA']):
        j=(i+1)%4
        t1=np.arctan2(pts[i][1],pts[i][0]);t2=np.arctan2(pts[j][1],pts[j][0])
        d=(t2-t1)%(2*np.pi)
        mid=t1+d/2
        out[nm]=np.array([np.cos(mid),np.sin(mid)])
    return out

# control: reproduce G3. cfix: angle at D(3) between X and C(2)... wait ang CPD is AT X: vertex for angV is the vertex of the angle.
# hmm — in angV(pts,X,v,o) the angle vertex is v. ang CPD has vertex P=X — NOT expressible in angV form!
# G3 constraints: ang ADB fixed (vertex D) = ang CPD (vertex X!) and ang ADP (vertex D, rays DA,DX) = ang PCB (vertex C).
# need angle-at-X primitive: angle CXD etc. extend grammar: ('atX', v1,v2) angle v1-X-v2.
print('mixed scan: extending grammar with atX angles',flush=True)

def make_resid2(pts,cfix,cxx):
    # cfix: ('atX',v1,v2,(fv,fo1,fo2)): angle v1-X-v2 equals fixed angle
    # cxx: ('atX',v1,v2,(w,wo)): angle v1-X-v2 equals angle at w between X,wo  OR fixed mixing
    fv,fo1,fo2=cfix[3]
    fixed=angat(pts[fo1],pts[fv],pts[fo2])
    def resid(X):
        a1=angat(pts[cfix[1]],X,pts[cfix[2]])-fixed
        if cxx[0]=='atX':
            a2=angat(pts[cxx[1]],X,pts[cxx[2]])-angV(pts,X,cxx[3][0],cxx[3][1])
        else:
            (g1,h1),(g2,h2)=cxx[1],cxx[2]
            a2=angV(pts,X,g1,h1)-angV(pts,X,g2,h2)
        return np.array([a1,a2])
    return resid

random.seed(int(__import__("sys").argv[1]) if len(__import__("sys").argv)>1 else 61)
gq=gen_cyc(6,5)
print('ready',flush=True)
f=open('mixed_hits5.log','a')
t0=time.time();nt=0;nh=0
while time.time()-t0<1700:
    nt+=1
    # random: cfix: atX pair + fixed triple; cxx: atX pair + (vertex,other)
    v1,v2=random.sample(range(4),2)
    fv,fo1,fo2=random.sample(range(4),3)
    cfix=('atX',v1,v2,(fv,fo1,fo2))
    w1,w2=random.sample(range(4),2)
    wv,wo=random.sample(range(4),2)
    cxx=('atX',w1,w2,(wv,wo))
    if random.random()<0.5:
        g1,g2=random.sample(range(4),2)
        h1=random.choice([x for x in range(4) if x!=g1])
        h2=random.choice([x for x in range(4) if x!=g2])
        cxx=('vXv',(g1,h1),(g2,h2))
    used={v1,v2,fv,fo1,fo2,w1,w2,wv,wo}
    if len(used)<4: continue
    sols=[];ok=True;ngood=0
    for pts in gq:
        resid=make_resid2(pts,cfix,cxx)
        xi=[x for x in solve_sys(pts,resid) if inside(x,pts)]
        if len(xi)==1: ngood+=1;sols.append(xi[0])
        else: sols.append(None)
    if ngood<2: continue
    pairs=[(p,x) for p,x in zip(gq,sols) if x is not None]
    keys={}
    for pts,X in pairs:
        am=arcmids(pts)
        qs={'ADBC':lineX(pts[0],pts[3],pts[1],pts[2]),'ABCD':lineX(pts[0],pts[1],pts[2],pts[3]),'diag':lineX(pts[0],pts[2],pts[1],pts[3])}
        for amn,amp in am.items():
            for qn,q in qs.items():
                if q is None: continue
                keys.setdefault((amn,qn),[]).append(coldev(X,amp,q))
            # X collinear with arcmid and a vertex
            for vi in range(4):
                keys.setdefault((amn,'V%d'%vi),[]).append(coldev(X,amp,pts[vi]))
        # concyclicity: X with two vertices + one arcmid -> test equal power / use circle through 2pts+X check 4th
        import itertools as _it
        for v1,v2 in _it.combinations(range(4),2):
            for amn,amp in am.items():
                try:
                    cc=circumcenter(pts[v1],pts[v2],X)
                    r=np.linalg.norm(pts[v1]-cc)
                    keys.setdefault(('concyc',v1,v2,amn),[]).append(abs(np.linalg.norm(amp-cc)-r))
                except Exception: pass
    hit=False
    for k,v in keys.items():
        if len(v)==len(pairs) and max(v)<1e-9:
            # exclude X=diagonal-intersection degeneracy: check X not on both diagonals
            ond=[]
            for pts,X in pairs:
                ond.append(min(coldev(pts[0],pts[2],X),coldev(pts[1],pts[3],X)))
            if max(ond)<1e-9: break  # degenerate
            # auto-kill G3-wiring-variants: triangle Xpair ~ Mpair similarity test
            g3kill=False
            try:
                ptsX=pairs[0]
                pts0,X0=ptsX
                am0=arcmids(pts0)[k[0]]
                ta=[round(angat(X0,pts0[cfix[1]],X0 if False else pts0[cfix[2]]),4)]
                def tri_sig(P1,P2,P3):
                    return sorted([angat(P2,P1,P3),angat(P1,P2,P3),angat(P1,P3,P2)])
                s1=tri_sig(X0,pts0[cfix[1]],pts0[cfix[2]])
                others=[x for x in range(4) if x not in (cfix[1],cfix[2])]
                s2=tri_sig(am0,pts0[others[0]],pts0[others[1]])
                if max(abs(a-b) for a,b in zip(s1,s2))<1e-7: g3kill=True
            except Exception: pass
            if g3kill:
                print('G3VARIANT-killed',cfix,cxx,k,flush=True)
                break
            nh+=1;hit=True
            f.write(f'MIXED {cfix} {cxx} {k}\n');f.flush()
            print('HIT',cfix,cxx,k,flush=True)
    if nt%100==0: print('progress',nt,nh,'%.0fs'%(time.time()-t0),flush=True)
print('DONE3',nt,nh,flush=True)
