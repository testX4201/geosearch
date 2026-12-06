import pickle, numpy as np, json
d=pickle.load(open('gpu_enum_hits.pkl','rb'))
res,names=d['res'],d['names']

def incenter(A,B,C):
    a=np.linalg.norm(B-C);b=np.linalg.norm(A-C);c=np.linalg.norm(A-B)
    return (a*A+b*B+c*C)/(a+b+c)
def ortho(A,B,C):
    # circumcenter
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    cc=np.array([ux,uy])
    return A+B+C-2*cc
def ccen(A,B,C):
    d=2*(A[0]*(B[1]-C[1])+B[0]*(C[1]-A[1])+C[0]*(A[1]-B[1]))
    if abs(d)<1e-13: return None
    a2,b2,c2=A@A,B@B,C@C
    ux=(a2*(B[1]-C[1])+b2*(C[1]-A[1])+c2*(A[1]-B[1]))/d
    uy=(a2*(C[0]-B[0])+b2*(A[0]-C[0])+c2*(B[0]-A[0]))/d
    return np.array([ux,uy])
def lineX(P1,P2,P3,P4):
    x1,y1=P1;x2,y2=P2;x3,y3=P3;x4,y4=P4
    d=(x1-x2)*(y3-y4)-(y1-y2)*(x3-x4)
    if abs(d)<1e-13: return None
    px=((x1*y2-y1*x2)*(x3-x4)-(x1-x2)*(x3*y4-y3*x4))/d
    py=((x1*y2-y1*x2)*(y3-y4)-(y1-y2)*(x3*y4-y3*x4))/d
    return np.array([px,py])
def proj(P,X,Y):
    v=Y-X;n2=v@v
    if n2<1e-13: return None
    return X+np.dot(P-X,v)/n2*v
def refl(P,X,Y):
    fp=proj(P,X,Y)
    return None if fp is None else 2*fp-P

def build(A,B,C,D):
    pts={'A':A,'B':B,'C':C,'D':D}
    V={'A':A,'B':B,'C':C,'D':D}
    for x,y in [('A','B'),('A','C'),('A','D'),('B','C'),('B','D'),('C','D')]:
        V['mid(%s%s)'%(x,y)]=(V[x]+V[y])/2
    for tri in ['ABC','ABD','ACD','BCD']:
        P=[V[t] for t in tri]
        V['ortho(%s)'%tri]=ortho(*P)
        V['incen(%s)'%tri]=incenter(*P)
        V['centr(%s)'%tri]=sum(P)/3
        V['ccen(%s)'%tri]=ccen(*P)
    V['inter(AB,CD)']=lineX(A,B,C,D)
    V['inter(BC,DA)']=lineX(B,C,D,A)
    V['inter(AC,BD)']=lineX(A,C,B,D)
    for x in 'ABCD':
        for yz in [('B','C'),('C','D'),('B','D'),('D','A'),('A','C'),('A','B')]:
            if x in yz: continue
            nm='%s%s'%yz
            V['proj(%s,%s)'%(x,nm)]=proj(V[x],V[yz[0]],V[yz[1]])
            V['refl(%s,%s)'%(x,nm)]=refl(V[x],V[yz[0]],V[yz[1]])
    return V

def collv(a,b,c):
    v1,v2=b-a,c-a
    nv=np.linalg.norm(v1)*np.linalg.norm(v2)
    if nv<1e-12: return 999.
    return abs(np.cross(v1,v2))/nv
def circ4(a,b,c,dd):
    c0=ccen(a,b,c)
    if c0 is None: return 999.
    r=np.linalg.norm(a-c0)
    return abs(np.linalg.norm(dd-c0)-r)

rng=np.random.RandomState(0)
quads=[]
while len(quads)<6:
    angs=np.sort(rng.rand(4)*2*np.pi)
    gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
    if min(gaps)<0.4 or max(gaps)>3.3: continue
    quads.append([np.array([np.cos(a),np.sin(a)]) for a in angs])
gquads=[rng.rand(4,2)*2-1 for _ in range(4)]

out=[]
for kind,idx,score,nm in res:
    # triviality prescreen: hub intersections
    nml=list(nm)
    skip=False
    for n in nml:
        if n.startswith('inter('):
            xy=n[6:9].replace(',','')
    worst=0;bad=False
    for q in quads:
        V=build(*q)
        try: pts=[V[n] for n in nml]
        except KeyError: bad=True;break
        if any(p is None for p in pts): bad=True;break
        if kind=='coll': worst=max(worst,collv(*pts[:3]))
        else: worst=max(worst,circ4(*pts[:4]))
    if bad or worst>1e-9:
        out.append((score,kind,nml,'fp %.1e'%worst));continue
    gworst=0;gbad=False
    for q in gquads:
        V=build(*[np.array(p) for p in q])
        try: pts=[V[n] for n in nml]
        except KeyError: gbad=True;break
        if any(p is None for p in pts): gbad=True;break
        if kind=='coll': gworst=max(gworst,collv(*pts[:3]))
        else: gworst=max(gworst,circ4(*pts[:4]))
    tag='NONCYCLIC' if (not gbad and gworst<1e-9) else 'exact-cyclic'
    out.append((score,kind,nml,'%s gen%.1e'%(tag,gworst)))
exact=[o for o in out if 'exact-cyclic' in o[3]]
print('exact-cyclic survivors:',len(exact),'of',len(res))
for o in exact[:25]:
    print(round(o[0],2),o[1],' '.join(o[2]))
json.dump([{'score':o[0],'kind':o[1],'pts':o[2],'tag':o[3]} for o in exact],open('enum_exact.json','w'))
