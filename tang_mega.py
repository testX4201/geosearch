"""Tangential-quadrilateral object-soup scan (fresh lane, post-MIX1 mandate).
Pool: vertices, incenter I, touchpoints KLMN, EFPQ, diagonal midpoints,
subtriangle incenters+touchpoints (PAB,PBC,PCD,PDA,ABC,BCD,CDA,DAB),
touchpoint-chord intersections, vertex circumcenters.
Tests: exact collinear triples + concyclic quadruples across all quads.
Logs hits incrementally to tang_mega_hits.log with triviality tags."""
import numpy as np, time, sys
from itertools import combinations
from tangential_scan import tangential_quad, lineX, circle3

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def foot(P,X,Y):
    v=Y-X;n2=v@v
    if n2<1e-15: return None
    return X+np.dot(P-X,v)/n2*v
def excenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (-a*A+b*B+c*C)/(-a+b+c)

def build(angs):
    try:
        A,B,C,D,K,L,M,N=tangential_quad(angs)
    except Exception:
        return None
    V={'A':A,'B':B,'C':C,'D':D,'I':np.array([0.0,0.0]),'K':K,'L':L,'M':M,'N':N}
    E=lineX(A,B,C,D);F=lineX(B,C,D,A);P=lineX(A,C,B,D)
    if any(x is None for x in (E,F,P)): return None
    V['E'],V['F'],V['P']=E,F,P
    V['Mac']=(A+C)/2;V['Mbd']=(B+D)/2
    # touchpoint chord intersections
    for nm,(p1,p2,p3,p4) in {'KMcLN':('K','M','L','N'),'KNcLM':('K','N','L','M')}.items():
        x=lineX(V[p1],V[p2],V[p3],V[p4])
        if x is not None: V[nm]=x
    # subtriangle incenters + touchpoints + excenters(opposite first vertex)
    tris={'PAB':('P','A','B'),'PBC':('P','B','C'),'PCD':('P','C','D'),'PDA':('P','D','A'),
          'ABC':('A','B','C'),'BCD':('B','C','D'),'CDA':('C','D','A'),'DAB':('D','A','B'),
          'EAD':('E','A','D'),'EBC':('E','B','C'),'FAB':('F','A','B'),'FCD':('F','C','D')}
    for tn,(x,y,z) in tris.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None or Y is None or Z is None: continue
        if min(np.linalg.norm(X-Y),np.linalg.norm(Y-Z),np.linalg.norm(X-Z))<1e-8: continue
        ic=incenter(X,Y,Z);V['i'+tn]=ic
        try: V['x'+tn]=excenter(X,Y,Z)
        except Exception: pass
        fp=foot(ic,Y,Z)  # touchpoint opposite x on line of the other two named verts
        if fp is not None: V['t'+tn]=fp
    # circumcenters of the P-triangles + E,F triangles
    for tn,(x,y,z) in {'cPAB':('P','A','B'),'cPCD':('P','C','D'),'cPBC':('P','B','C'),'cPDA':('P','D','A'),
                       'cEAD':('E','A','D'),'cEBC':('E','B','C'),'cFAB':('F','A','B'),'cFCD':('F','C','D')}.items():
        X,Y,Z=V.get(x),V.get(y),V.get(z)
        if X is None: continue
        cc,_=circle3(X,Y,Z)
        if cc is not None: V[tn]=cc
    if any(not np.all(np.isfinite(v)) for v in V.values()): return None
    if max(np.linalg.norm(v) for v in V.values())>1e3: return None
    return V

def coll3(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 1.0
    return abs(np.cross(v1,v2))/n1/n2

def concyc4(P1,P2,P3,P4):
    # reject near-collinear base triples (disguised collinearity passes scale-invariant circle test)
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 1.0
    if abs(np.cross(v1,v2))/n1/n2 < 0.02: return 1.0
    cc,r=circle3(P1,P2,P3)
    if cc is None or r is None or r<1e-9 or r>200: return 1.0
    return abs(np.linalg.norm(P4-cc)-r)/max(r,1e-9)

def main(seed0=0,nq=60,t0=None):
    rng=np.random.RandomState(seed0)
    quads=[]
    tries=0
    while len(quads)<nq and tries<20000:
        tries+=1
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.35 or max(gaps)>3.6: continue
        V=build(angs)
        if V is not None: quads.append(V)
    print('built',len(quads),'tangential quads',flush=True)
    names=sorted(set.intersection(*[set(q.keys()) for q in quads]))
    print('common pool size:',len(names),flush=True)
    # construction-collinearity kill table: triples trivially collinear by construction
    CONSTR=set()
    for grp in [('A','B','K'),('B','C','L'),('C','D','M'),('D','A','N'),
                ('A','B','E'),('C','D','E'),('A','D','F'),('B','C','F'),
                ('A','C','P'),('B','D','P'),('K','M','KMcLN'),('L','N','KMcLN'),
                ('K','N','KNcLM'),('L','M','KNcLM')]:
        CONSTR.add(tuple(sorted(grp)))
    out=open('tang_mega_hits.log','a')
    tstart=time.time()
    # construction lines of quad 0: if a triple already sits on one of the 8 base lines, it's trivial
    q0=quads[0]
    baselines=[]
    for nm,xy in {'AB':('A','B'),'BC':('B','C'),'CD':('C','D'),'DA':('D','A'),'AC':('A','C'),'BD':('B','D'),'EF':('E','F'),'KM':('K','M'),'LN':('L','N'),'KN':('K','N'),'LM':('L','M')}.items():
        baselines.append((q0[xy[0]],q0[xy[1]]))
    def on_baseline(tri):
        pts=[q0[t] for t in tri]
        for X,Y in baselines:
            if all(coll3(X,Y,p)<1e-9 for p in pts): return True
        return False
    # triviality: all three names internal to one subtriangle construction (incenter/excenter/vertex bisectors etc)
    trimem={}
    for tn in ('PAB','PBC','PCD','PDA','ABC','BCD','CDA','DAB','EAD','EBC','FAB','FCD'):
        members=set(tn)|{'i'+tn,'x'+tn,'t'+tn,'c'+tn}
        trimem[tn]=members
    def internal(tri):
        for tn,mem in trimem.items():
            if all(t in mem for t in tri): return True
        return False
    # ---- collinear triple scan ----
    hits=[]
    ntest=0
    for tri in combinations(names,3):
        key=tuple(sorted(tri))
        if key in CONSTR: continue
        if on_baseline(tri): continue
        if internal(tri): continue
        ntest+=1
        mx=0.0;ok=True
        for q in quads[:10]:
            try: d=coll3(q[tri[0]],q[tri[1]],q[tri[2]])
            except Exception: ok=False;break
            if d>1e-8: ok=False;break
            mx=max(mx,d)
        if ok:
            # confirm on remaining quads
            mx2=mx
            for q in quads[10:]:
                d=coll3(q[tri[0]],q[tri[1]],q[tri[2]])
                mx2=max(mx2,d)
            hits.append(('COLL',tri,mx2))
    print('collinear hits:',len(hits),'of',ntest,'tested',flush=True)
    for h in sorted(hits,key=lambda x:x[2])[:200]:
        print('  ',h,flush=True);out.write(str(h)+'\n');out.flush()
    # ---- concyclic quadruple scan (subsampled: must contain at least one non-vertex point) ----
    base={'A','B','C','D'}
    hits2=[]
    ntest2=0
    for quad in combinations(names,4):
        if all(x in base for x in quad): continue
        ntest2+=1
        mx=0.0;ok=True
        for q in quads[:10]:
            # test all 3 circle choices? just test P4 on circle(123) for each permutation role
            best=1.0
            try:
                for perm in ((0,1,2,3),(0,1,3,2),(0,2,3,1),(1,2,3,0)):
                    pts=[q[quad[perm[0]]],q[quad[perm[1]]],q[quad[perm[2]]],q[quad[perm[3]]]]
                    best=min(best,concyc4(*pts))
            except Exception: ok=False;break
            if best>1e-8: ok=False;break
            mx=max(mx,best)
        if ok:
            mx2=mx
            for q in quads[10:]:
                best=1.0
                for perm in ((0,1,2,3),(0,1,3,2),(0,2,3,1),(1,2,3,0)):
                    pts=[q[quad[perm[0]]],q[quad[perm[1]]],q[quad[perm[2]]],q[quad[perm[3]]]]
                    best=min(best,concyc4(*pts))
                mx2=max(mx2,best)
            if mx2<1e-8:
                hits2.append(('CONCYC',quad,mx2))
    print('concyc hits:',len(hits2),'of',ntest2,'tested','elapsed',time.time()-tstart,flush=True)
    for h in sorted(hits2,key=lambda x:x[2])[:300]:
        print('  ',h,flush=True);out.write(str(h)+'\n');out.flush()
    out.close()
    print('DONE',time.time()-tstart,flush=True)

if __name__=='__main__':
    seed=int(sys.argv[1]) if len(sys.argv)>1 else 0
    nq=int(sys.argv[2]) if len(sys.argv)>2 else 60
    main(seed,nq)
