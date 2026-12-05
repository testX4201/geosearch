import numpy as np

def gen_cyc(seed, harmonic):
    rng = np.random.RandomState(seed)
    for _ in range(200):
        arcs = np.sort(rng.uniform(0.3, 5.0, 4))
        # ensure sum < 2pi - margin by scaling
        tot = arcs.sum()
        if tot < 2*np.pi - 0.4:
            break
    a,b,c,d = arcs
    if harmonic:
        # enforce sin(a/2)sin(c/2)=sin(b/2)sin(d/2) by Newton on c
        def f(cc):
            return np.sin(a/2)*np.sin(cc/2)-np.sin(b/2)*np.sin(d/2)
        cc = c
        for _ in range(60):
            h=1e-9
            df = (f(cc+h)-f(cc))/h
            if abs(df)<1e-12: break
            cc -= f(cc)/df
            cc = max(0.25, min(5.0, cc))
        # rescale to keep total < 2pi
        tot = a+b+cc+d
        if tot > 2*np.pi-0.4:
            sc = (2*np.pi-0.4)/tot
            a,b,cc,d = a*sc,b*sc,cc*sc,d*sc
        c = cc
    th = [0.0]
    for x in (a,b,c,d):
        th.append(th[-1]+x)
    th = th[:-1]
    pts = [np.array([np.cos(t), np.sin(t)]) for t in th]
    return pts  # A,B,C,D on unit circle in order

def lx(p1,p2,p3,p4):
    d1 = p2-p1; d2 = p4-p3
    A = np.array([[d1[0],-d2[0]],[d1[1],-d2[1]]])
    det = np.linalg.det(A)
    if abs(det)<1e-12: return None
    t = np.linalg.solve(A, p3-p1)[0]
    return p1 + t*d1

def mid(p,q): return (p+q)/2
def foot(p,a,b):
    d = b-a
    t = np.dot(p-a,d)/np.dot(d,d)
    return a+t*d

def secX(cpts, p, q, v):
    # second intersection of line p-q with circumcircle of A,B,C,D (unit circle centered origin!)
    # circle is unit circle centered at 0
    d = q-p; d = d/np.linalg.norm(d)
    # solve |p+t d|^2 = 1
    aa = 1.0
    bb = 2*np.dot(p,d)
    cc = np.dot(p,p)-1
    disc = bb*bb-4*cc
    if disc<0: return None
    r1 = (-bb+np.sqrt(disc))/2; r2 = (-bb-np.sqrt(disc))/2
    x1 = p+r1*d; x2 = p+r2*d
    tv = np.dot(v-p,d)
    # pick the one that is not v
    if abs(r1-tv) < abs(r2-tv):
        return x2
    return x1

def build(pts):
    A,B,C,D = pts
    O = np.array([0.0,0.0])
    # E = intersection of diagonals AC,BD? or AB,CD? assume ACxBD
    E = lx(A,C,B,D)
    # tangents at A,C meet Tac: tangent at P perpendicular to OP
    def tangent_line(P):
        n = P.copy()  # normal direction is OP for unit circle
        # line: n . (x - P) = 0
        return P, n
    def tan_isect(P,Q):
        p1,n1 = tangent_line(P); p2,n2 = tangent_line(Q)
        # solve n1.x = n1.p1, n2.x = n2.p2
        M = np.array([n1,n2])
        rhs = np.array([np.dot(n1,p1), np.dot(n2,p2)])
        return np.linalg.solve(M,rhs)
    Tac = tan_isect(A,C)
    Tbd = tan_isect(B,D)
    Mab = mid(A,B); Mbc = mid(B,C); Mcd = mid(C,D); Mda = mid(D,A)
    seeds = [A,B,C,D,E,O,Tac,Tbd,Mab,Mbc,Mcd,Mda]
    return seeds

def apply_op(op, objs):
    kind = op[0]
    if kind=='lx': return lx(objs[op[1]],objs[op[2]],objs[op[3]],objs[op[4]])
    if kind=='mid': return mid(objs[op[1]],objs[op[2]])
    if kind=='foot': return foot(objs[op[1]],objs[op[2]],objs[op[3]])
    if kind=='secX': return secX(None, objs[op[1]], objs[op[1]]+ (objs[op[1]]-objs[op[1]]), None)
    raise ValueError

def run_chain(ops, seeds):
    objs = list(seeds)
    for op in ops:
        if op[0]=='lx': objs.append(lx(objs[op[1]],objs[op[2]],objs[op[3]],objs[op[4]]))
        elif op[0]=='mid': objs.append(mid(objs[op[1]],objs[op[2]]))
        elif op[0]=='foot': objs.append(foot(objs[op[1]],objs[op[2]],objs[op[3]]))
        elif op[0]=='secX':
            # need line: the scan's secX(i,v) — unknown exact semantics; skip
            return None
    return objs

def concyc4(p,q,r,s):
    # residual: oriented — use circle through p,q,r and test s
    M = np.array([[2*(q[0]-p[0]),2*(q[1]-p[1])],[2*(r[0]-p[0]),2*(r[1]-p[1])]])
    rhs = np.array([q@q-p@p, r@r-p@p])
    try: c = np.linalg.solve(M,rhs)
    except: return 99
    R2 = (p-c)@(p-c)
    return abs((s-c)@(s-c)-R2)/max(R2,1e-9)

# the ccyc hit: objs 12,13,14,15 built by:
ops = [('foot',1,8,5),('mid',10,1),('foot',1,5,9),('foot',2,5,6)]
for harm in (True,False):
    devs=[]
    for seed in range(8):
        pts = gen_cyc(seed*7+3, harm)
        seeds = build(pts)
        objs = run_chain(ops, seeds)
        if objs is None or any(o is None for o in objs[-4:]):
            devs.append(None); continue
        devs.append(concyc4(objs[12],objs[13],objs[14],objs[15]))
    print('harmonic' if harm else 'generic ', devs)
