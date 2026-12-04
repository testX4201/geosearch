"""fp64 verify orthodiagonal scan hits; test orthodiagonal-specific vs general quads."""
import numpy as np,re

def line_pp(p,q):
    a=p[1]-q[1];b=q[0]-p[0];c=p[0]*q[1]-q[0]*p[1]
    return np.array([a,b,c])/max(np.hypot(a,b),1e-13)
def inter_ll(l1,l2):
    cr=np.cross(l1,l2)
    if abs(cr[2])<1e-13:return np.array([np.nan,np.nan])
    return cr[:2]/cr[2]
def proj(pt,l):
    d=(l@np.array([pt[0],pt[1],1.0]))/(l[0]**2+l[1]**2)
    return pt-d*l[:2]
def refl(pt,l):
    d=2*(l@np.array([pt[0],pt[1],1.0]))/(l[0]**2+l[1]**2)
    return pt-d*l[:2]
def orthocenter(p,q,r):
    l1=line_pp(q,r);l2=line_pp(p,r)
    na1,nb1=-l1[1],l1[0]
    alt1=np.array([na1,nb1,-(na1*p[0]+nb1*p[1])])
    na2,nb2=-l2[1],l2[0]
    alt2=np.array([na2,nb2,-(na2*q[0]+nb2*q[1])])
    return inter_ll(alt1,alt2)
def circumcenter(p,q,r):
    d=2*(p[0]*(q[1]-r[1])+q[0]*(r[1]-p[1])+r[0]*(p[1]-q[1]))
    if abs(d)<1e-13:return np.array([np.nan,np.nan])
    p2=p@p;q2=q@q;r2=r@r
    return np.array([(p2*(q[1]-r[1])+q2*(r[1]-p[1])+r2*(p[1]-q[1]))/d,
                     (p2*(r[0]-q[0])+q2*(p[0]-r[0])+r2*(q[0]-p[0]))/d])
def incenter(p,q,r):
    a=np.linalg.norm(q-r);b=np.linalg.norm(p-r);c=np.linalg.norm(p-q)
    return (a*p+b*q+c*r)/(a+b+c)
def centroid(p,q,r):return (p+q+r)/3

LN={'AB':(0,1),'BC':(1,2),'CD':(2,3),'DA':(3,0),'AC':(0,2),'BD':(1,3)}

def eval_pt(nm,P):
    nm=nm.strip()
    if nm in'ABCD'and len(nm)==1:return P['ABCD'.index(nm)]
    m=re.match(r'^mid\((\w\w)\)$',nm)
    if m:
        i,j=LN[m.group(1)];return (P[i]+P[j])/2
    m=re.match(r'^(ortho|centr|ccen|incen)\((\w)(\w)(\w)\)$',nm)
    if m:
        f={'ortho':orthocenter,'centr':centroid,'ccen':circumcenter,'incen':incenter}[m.group(1)]
        return f(*[P['ABCD'.index(x)]for x in m.groups()[1:]])
    m=re.match(r'^X\((\w\w)x(\w\w)\)$',nm)
    if m:
        l1=line_pp(P[LN[m.group(1)][0]],P[LN[m.group(1)][1]])
        l2=line_pp(P[LN[m.group(2)][0]],P[LN[m.group(2)][1]])
        return inter_ll(l1,l2)
    m=re.match(r'^(pr|rfl)\((\w),(\w\w)\)$',nm)
    if m:
        f=proj if m.group(1)=='pr'else refl
        pt=P['ABCD'.index(m.group(2))]
        l=line_pp(P[LN[m.group(3)][0]],P[LN[m.group(3)][1]])
        return f(pt,l)
    m=re.match(r'^X2\((.+),(.+)x(\w\w)\)$',nm)
    if m:
        inner=m.group(1)+','+m.group(2)
        # split inner at top-level comma
        depth=0;spliti=None
        for k,ch in enumerate(inner):
            if ch=='(':depth+=1
            if ch==')':depth-=1
            if ch==','and depth==0:spliti=k;break
        p1=eval_pt(inner[:spliti],P);p2=eval_pt(inner[spliti+1:],P)
        l3=line_pp(P[LN[m.group(3)][0]],P[LN[m.group(3)][1]])
        return inter_ll(line_pp(p1,p2),l3)
    raise ValueError('cannot parse '+nm)

def verify_coll(sig,P):
    a,b,c=[eval_pt(x,P)for x in sig]
    if any(np.isnan(p).any()for p in(a,b,c)):return np.nan
    area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    scale=max(np.linalg.norm(b-a)*np.linalg.norm(c-a),1e-9)
    return abs(area)/scale

def test(sig,ntrials=60):
    rng=np.random.default_rng(42)
    worst_o=0.0;worst_g=0.0
    for t in range(ntrials):
        # orthodiagonal
        aa,cc,bb,dd=rng.random(4)*2+0.3
        P=np.array([[aa,0],[0,bb],[-cc,0],[0,-dd]])
        e=verify_coll(sig,P)
        if not np.isnan(e):worst_o=max(worst_o,e)
        # general quad
        G=rng.random((4,2))*3
        e2=verify_coll(sig,G)
        if not np.isnan(e2):worst_g=max(worst_g,e2)
    return worst_o,worst_g

if __name__=='__main__':
    import pickle,sys
    d=pickle.load(open('/tmp/gpu_ortho_hits.pkl','rb'))
    res=d['res']
    def baselines(nm):
        out=set()
        if len(nm)==1 and nm in'ABCD':
            return {'A':{'AB','DA','AC'},'B':{'AB','BC','BD'},'C':{'BC','CD','AC'},'D':{'CD','DA','BD'}}[nm]
        m=re.search(r'x(AB|BC|CD|DA|AC|BD)\)$',nm)
        if m:out.add(m.group(1))
        if nm.startswith('mid('):out.add(nm[4:-1])
        if nm.startswith(('pr(','rfl(')):out.add(nm.split(',')[1].rstrip(')'))
        if nm.startswith('X(ACxBD)'):out.update(['AC','BD'])
        if nm.startswith('X(ABxCD)'):out.update(['AB','CD'])
        if nm.startswith('X(BCxDA)'):out.update(['BC','DA'])
        return out
    tested=0
    for r in sorted(res,key=lambda x:-x[1]):
        kind,sh,sig=r
        if kind!='coll':continue
        bl=[baselines(x)for x in sig]
        if (bl[0]&bl[1])or(bl[1]&bl[2])or(bl[0]&bl[2]):continue
        try:
            wo,wg=test(sig)
        except Exception as ex:
            continue
        tested+=1
        tag=''
        if wo<1e-9 and wg>1e-3:tag=' *** ORTHODIAGONAL-SPECIFIC THEOREM ***'
        elif wo<1e-9:tag=' (true but general — not hypothesis-forced)'
        print('ortho-err %.2e general-err %.2e %s%s'%(wo,wg,sig,tag),flush=True)
        if tested>=17:break
