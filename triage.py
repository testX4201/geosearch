import numpy as np,json,glob,re,sys
def lineX(P1,P2,P3,P4):
    d=P2-P1;e=P4-P3
    M=np.array([[d[0],-e[0]],[d[1],-e[1]]])
    if abs(np.linalg.det(M))<1e-11: return None
    s,t=np.linalg.solve(M,P3-P1)
    return P1+s*d
def circle3(p1,p2,p3):
    Z=np.array([[p1[0],p1[1],1],[p2[0],p2[1],1],[p3[0],p3[1],1]])
    rhs=-np.array([p1@p1,p2@p2,p3@p3])
    try: f,g,h=np.linalg.solve(Z,rhs)
    except Exception: return None,None
    return np.array([-f/2,-g/2]),np.sqrt(max((f*f+g*g)/4-h,0))
def secinter(A,B,C,D):
    """second intersection of line AB with circle ACD"""
    ctr,r=circle3(A,C,D)
    if ctr is None: return None
    d=B-A;n=np.linalg.norm(d)
    if n<1e-12: return None
    d=d/n
    f=A-ctr
    b=f@d;cc=f@f-r*r
    disc=b*b-cc
    if disc<0: return None
    s=np.sqrt(disc)
    # intersections at t=-b±s; A is one of them; take the other
    p1=A+(-b+s)*d;p2=A+(-b-s)*d
    return p1 if np.linalg.norm(p2-A)<np.linalg.norm(p1-A) else p2
def proj(P,L1,L2):
    d=L2-L1;dd=d@d
    if dd<1e-12: return None
    return L1+((P-L1)@d/dd)*d
def cc(P1,P2,P3):
    ctr,r=circle3(P1,P2,P3)
    return ctr
def parse_cfg(cfgtext):
    """parse GeoGen ConfigurationString into a dict of construction steps"""
    steps=[]
    for line in cfgtext.strip().split('\n'):
        line=line.strip()
        if line.startswith('CyclicQuadrilateral') or line.startswith('Quadrilateral') or line.startswith('Triangle'):
            continue
        m=re.match(r'(\w+)\s*=\s*(\w+)\((.*)\)',line)
        if m:
            steps.append((m.group(1),m.group(2),[x.strip() for x in m.group(3).split(',')]))
    return steps
def build(steps,quad):
    pts={'A':quad[0],'B':quad[1],'C':quad[2],'D':quad[3]}
    for nm,op,args in steps:
        try:
            P=[pts[a] for a in args]
        except KeyError:
            return None
        r=None
        if op=='IntersectionOfLinesFromPoints': r=lineX(*P)
        elif op=='Midpoint': r=(P[0]+P[1])/2
        elif op=='SecondIntersectionOfCircleAndLineFromPoints': r=secinter(*P)
        elif op=='PerpendicularProjectionOnLineFromPoints': r=proj(*P)
        elif op=='Circumcenter': r=cc(*P)
        elif op=='ReflectionInLineFromPoints':
            ft=proj(P[0],P[1],P[2])
            r=None if ft is None else 2*ft-P[0]
        elif op=='Centroid': r=(P[0]+P[1]+P[2])/3
        elif op=='Orthocenter':
            # orthocenter of triangle
            h1=lineX(P[0],P[0]+np.array([-(P[2][1]-P[1][1]),P[2][0]-P[1][0]]),P[1],P[1]+np.array([-(P[2][1]-P[0][1]),P[2][0]-P[0][0]]))
            r=h1
        elif op=='Incenter':
            a=np.linalg.norm(P[2]-P[1]);b=np.linalg.norm(P[2]-P[0]);c=np.linalg.norm(P[1]-P[0])
            r=(a*P[0]+b*P[1]+c*P[2])/(a+b+c)
        elif op=='OppositePointOnCircumcircle':
            # opposite point of arg0 on circumcircle of arg0,arg1,arg2 hmm — guess: antipode
            ctr,rr=circle3(P[0],P[1],P[2])
            r=None if ctr is None else 2*ctr-P[0]
        elif op=='MidpointOfArc':
            r=None  # skip — rare
        if r is None or not np.all(np.isfinite(r)):
            return None
        pts[nm]=r
    return pts
def parse_theorem(ts):
    ty=ts.split(':')[0]
    body=ts.split(':',1)[1].strip()
    return ty,body
def eval_theorem(ty,body,pts):
    try:
        if ty in ('CollinearPoints','ConcyclicPoints'):
            names=[x.strip() for x in body.split(',')]
            P=[pts[n] for n in names]
            if ty=='CollinearPoints':
                d=P[1]-P[0];e=P[2]-P[0]
                cr=abs(d[0]*e[1]-d[1]*e[0])
                return cr/max(np.linalg.norm(d)*np.linalg.norm(e),1e-12)
            else:
                ctr,r=circle3(P[0],P[1],P[2])
                if ctr is None or r<1e-12: return 1.0
                return max(abs(np.linalg.norm(p-ctr)-r)/r for p in P[3:])
        if ty=='ConcurrentLines':
            # body like [A, D], [B, I], [E, F]
            segs=re.findall(r'\[(\w+),\s*(\w+)\]',body)
            L=[(pts[a],pts[b]) for a,b in segs]
            X=lineX(*L[0],*L[1]) if False else lineX(L[0][0],L[0][1],L[1][0],L[1][1])
            if X is None: return 1.0
            d=L[2][1]-L[2][0];e=X-L[2][0]
            cr=abs(d[0]*e[1]-d[1]*e[0])
            return cr/max(np.linalg.norm(d)*np.linalg.norm(e),1e-12)
    except KeyError:
        return None
    return None
def salvage(path):
    raw=open(path).read()
    depth=0;in_str=False;esc=False;start=None;objs=[]
    for i,ch in enumerate(raw):
        if in_str:
            if esc: esc=False
            elif ch=='\\': esc=True
            elif ch=='"': in_str=False
            continue
        if ch=='"': in_str=True;continue
        if ch=='{':
            if depth==0 and start is None: start=i
            depth+=1
        elif ch=='}':
            depth-=1
            if depth==0 and start is not None:
                objs.append(raw[start:i+1]);start=None
    out=[]
    for o in objs:
        try: out.append(json.loads(o))
        except Exception: pass
    return out
def triage(ntrials=4):
    rng=np.random.RandomState(0)
    seen={}
    for f in sorted(glob.glob('/tmp/grun*/Examples/Output/JsonOutput/output_cyc*.json'))+sorted(glob.glob('/tmp/grun*/Examples/Output/JsonOutput/output_gen*.json')):
        for t in salvage(f):
            ts=t['TheoremString']
            ty=ts.split(':')[0]
            if ty not in ('CollinearPoints','ConcyclicPoints','ConcurrentLines'): continue
            r=t['Ranking']['TotalRanking']
            if ts not in seen or r>seen[ts][1]:
                seen[ts]=(t,r)
    rows=sorted(seen.items(),key=lambda kv:-kv[1][1])
    print(f'triaging {len(rows)} unique incidence theorems')
    verified=[];failed=[];unparse=[]
    for ts,(t,r) in rows:
        steps=parse_cfg(t['ConfigurationString'])
        ty,body=parse_theorem(ts)
        devs=[]
        for tr in range(ntrials):
            th=np.sort(rng.rand(4)*2*np.pi)
            quad=[np.array([np.cos(x),np.sin(x)]) for x in th]
            pts=build(steps,quad)
            if pts is None: break
            dev=eval_theorem(ty,body,pts)
            if dev is None: break
            devs.append(dev)
        if len(devs)==ntrials:
            mx=max(devs)
            if mx<1e-9: verified.append((ts,r,mx,t))
            else: failed.append((ts,r,mx))
        else:
            unparse.append((ts,r))
    print(f'VERIFIED exact: {len(verified)}, FAILED: {len(failed)}, unparseable/degenerate: {len(unparse)}')
    for ts,r,mx,t in verified[:20]:
        print(f'  V {r:.0f} {ts[:80]} dev{mx:.0e}')
    return verified,failed,unparse
if __name__=='__main__':
    triage()
