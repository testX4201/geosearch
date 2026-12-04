"""fp64 verification of gpu_deep hits: parse construction names, evaluate on fresh random cyclic quads."""
import numpy as np,re,sys,pickle

def line_pp(p,q):
    a=p[1]-q[1];b=q[0]-p[0];c=p[0]*q[1]-q[0]*p[1]
    return np.array([a,b,c])/np.hypot(a,b)
def inter_ll(l1,l2):
    cr=np.cross(l1,l2)
    if abs(cr[2])<1e-12:return np.array([np.nan,np.nan])
    return cr[:2]/cr[2]
def proj(pt,l):
    d=(l@np.array([pt[0],pt[1],1.0]))/(l[0]**2+l[1]**2)
    return pt-d*l[:2]
def refl(pt,l):
    d=2*(l@np.array([pt[0],pt[1],1.0]))/(l[0]**2+l[1]**2)
    return pt-d*l[:2]
def circ3(p,q,r):
    d=2*(p[0]*(q[1]-r[1])+q[0]*(r[1]-p[1])+r[0]*(p[1]-q[1]))
    if abs(d)<1e-13:return np.array([np.nan,np.nan]),np.nan
    p2=p@p;q2=q@q;r2=r@r
    cx=(p2*(q[1]-r[1])+q2*(r[1]-p[1])+r2*(p[1]-q[1]))/d
    cy=(p2*(r[0]-q[0])+q2*(p[0]-r[0])+r2*(q[0]-p[0]))/d
    c=np.array([cx,cy])
    return c,np.linalg.norm(p-c)
def orthocenter(p,q,r):
    l1=line_pp(q,r);l2=line_pp(p,r)
    na1,nb1=-l1[1],l1[0]
    alt1=np.array([na1,nb1,-(na1*p[0]+nb1*p[1])])
    na2,nb2=-l2[1],l2[0]
    alt2=np.array([na2,nb2,-(na2*q[0]+nb2*q[1])])
    return inter_ll(alt1,alt2)
def tangent_at(pt,cen):
    d=pt-cen
    a,b=d;c=-(a*pt[0]+b*pt[1])
    return np.array([a,b,c])/max(np.hypot(a,b),1e-12)
def circ_line_inter2(cen,rad,pt,l):
    f=proj(cen,l)
    return 2*f-pt
def circ_circ_inter(cen1,r1,cen2,r2):
    d=cen2-cen1;dd=d@d
    if dd<1e-12:return np.array([np.nan]*2),np.array([np.nan]*2)
    a=((r1*r1-r2*r2)/dd+1)/2
    h2=r1*r1/dd-a*a
    if h2<0:return np.array([np.nan]*2),np.array([np.nan]*2)
    m=cen1+a*d
    perp=np.array([-d[1],d[0]])/np.sqrt(dd)
    off=np.sqrt(max(h2,0))*perp
    return m+off,m-off

def split_args(s):
    out=[];depth=0;cur=''
    for ch in s:
        if ch==','and depth==0:out.append(cur);cur=''
        else:
            if ch=='('or ch=='<':depth+=1
            if ch==')'or ch=='>':depth-=1
            cur+=ch
    out.append(cur)
    return [x.strip() for x in out]

def eval_point(expr,P):
    expr=expr.strip()
    if expr in 'ABCD' and len(expr)==1:return P['ABCD'.index(expr)]
    m=re.match(r'^(\w+)\((.*)\)$',expr)
    if not m:raise ValueError('bad point '+expr)
    op=m.group(1);args=split_args(m.group(2))
    if op=='mid':return (eval_point(args[0],P)+eval_point(args[1],P))/2
    if op=='X':return inter_ll(eval_line(args[0],P),eval_line(args[1],P))
    if op=='pr':return proj(eval_point(args[0],P),eval_line(args[1],P))
    if op=='rfl':return refl(eval_point(args[0],P),eval_line(args[1],P))
    if op=='orth':
        if len(args)==1:
            pts3=parse_three_points(args[0])
        else:
            pts3=args
        return orthocenter(eval_point(pts3[0],P),eval_point(pts3[1],P),eval_point(pts3[2],P))
    if op=='cl2':
        cen,rad=eval_circ(args[2],P)
        return circ_line_inter2(cen,rad,eval_point(args[0],P),eval_line(args[1],P))
    if op in('cc1','cc2'):
        c1,r1=eval_circ(args[0],P);c2,r2=eval_circ(args[1],P)
        p1,p2=circ_circ_inter(c1,r1,c2,r2)
        return p1 if op=='cc1'else p2
    raise ValueError('unknown point op '+op)

def eval_line(expr,P):
    expr=expr.strip()
    vidx={'AB':(0,1),'BC':(1,2),'CD':(2,3),'DA':(3,0),'AC':(0,2),'BD':(1,3)}
    if expr in vidx:
        i,j=vidx[expr];return line_pp(P[i],P[j])
    if expr.startswith('tang') and len(expr)==5:
        pi=P['ABCD'.index(expr[4])]
        return np.array([pi[0],pi[1],-1.0])
    m=re.match(r'^(\w+)\((.*)\)$',expr)
    if not m:raise ValueError('bad line '+expr)
    op=m.group(1);args=split_args(m.group(2))
    if op=='L':return line_pp(eval_point(args[0],P),eval_point(args[1],P))
    if op=='tg':
        cen,rad=eval_circ(args[1],P)
        return tangent_at(eval_point(args[0],P),cen)
    raise ValueError('unknown line op '+op)

def eval_circ(expr,P):
    expr=expr.strip()
    if expr=='O0':return np.array([0.0,0.0]),1.0
    m=re.match(r'^c\((.*)\)$',expr)
    if not m:raise ValueError('bad circ '+expr)
    inner=m.group(1)
    # three consecutive point exprs concatenated — names like c(Crfl(B,AC)D) — parse greedily
    pts=parse_three_points(inner)
    return circ3(*[eval_point(x,P) for x in pts])

def parse_three_points(s):
    # points are either single letters A-D or func-exprs mid(...),rfl(...),pr(...),X(...),cl2(...),orth(...)
    out=[];i=0
    while i<len(s) and len(out)<3:
        if s[i] in 'ABCD':
            out.append(s[i]);i+=1
        else:
            j=i
            while j<len(s) and s[j]!='(':j+=1
            depth=0;k=j
            while k<len(s):
                if s[k]=='(':depth+=1
                if s[k]==')':depth-=1
                k+=1
                if depth==0:break
            out.append(s[i:k]);i=k
    return out

def verify_hit(kind,sig,ntrials=60,seed0=100):
    rng=np.random.default_rng(seed0)
    worst=0.0;fails=0
    for t in range(ntrials):
        ang=np.sort(rng.random(4)*2*np.pi)
        P=np.stack([np.cos(ang),np.sin(ang)],axis=1)
        try:
            if kind=='coll':
                a,b,c=[eval_point(x,P) for x in sig]
                area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
                scale=max(np.linalg.norm(b-a)*np.linalg.norm(c-a),1e-9)
                err=abs(area)/scale
            elif kind=='concyc':
                a,b,c,d=[eval_point(x,P) for x in sig]
                cen,rad=circ3(a,b,c)
                err=abs(np.linalg.norm(d-cen)-rad)
            elif kind=='concur':
                ls=[eval_line(x,P) for x in sig]
                l1,l2,l3=ls
                det=(l1[0]*(l2[1]*l3[2]-l3[1]*l2[2])-l1[1]*(l2[0]*l3[2]-l3[0]*l2[2])+l1[2]*(l2[0]*l3[1]-l3[0]*l2[1]))
                err=abs(det)
            elif kind=='tangpt':
                cen,rad=eval_circ(sig[1],P)
                pt=eval_point(sig[0],P);gm=eval_point(sig[2],P)
                tg=tangent_at(pt,cen)
                err=abs(tg@np.array([gm[0],gm[1],1.0]))
            elif kind in('para','perp'):
                l1=eval_line(sig[0],P);l2=eval_line(sig[1],P)
                if kind=='para':
                    err=abs(l1[0]*l2[1]-l1[1]*l2[0])
                else:
                    err=abs(l1[0]*l2[0]+l1[1]*l2[1])
            else:return None,None
            worst=max(worst,err)
        except Exception as e:
            fails+=1
    return worst,fails


def line_defpoints(expr,P):
    """points a line passes through by construction"""
    expr=expr.strip()
    if expr in('AB','BC','CD','DA','AC','BD'):return [P['ABCD'.index(expr[0])],P['ABCD'.index(expr[1])]]
    if re.match(r'^tang[A-D]$',expr):return [P['ABCD'.index(expr[4])]]
    m=re.match(r'^(\w+)\((.*)\)$',expr)
    if not m:return []
    op=m.group(1);args=split_args(m.group(2))
    if op=='L':
        try:return [eval_point(args[0],P),eval_point(args[1],P)]
        except Exception:return []
    if op=='tg':
        try:return [eval_point(args[0],P)]
        except Exception:return []
    return []

def concur_trivial(sig,ntrials=8,seed0=555):
    """numeric: does some construction-incident point lie on all three lines?"""
    rng=np.random.default_rng(seed0)
    for t in range(ntrials):
        ang=np.sort(rng.random(4)*2*np.pi)
        P=np.stack([np.cos(ang),np.sin(ang)],axis=1)
        try:
            ls=[eval_line(x,P) for x in sig]
            dp=[line_defpoints(x,P) for x in sig]
            # candidate points: union of defpoints of the FIRST line; test if it lies on other two (within fp64)
            for cand in dp[0]+dp[1]+dp[2]:
                if any(np.isnan(cand)):continue
                on=[]
                for l in ls:
                    nrm=np.hypot(l[0],l[1])
                    on.append(abs(l@np.array([cand[0],cand[1],1.0]))/max(nrm,1e-12)<1e-8)
                if all(on):return True
        except Exception:
            pass
    return False


def objects_degenerate(sig,ntrials=6,seed0=777):
    """numeric: any two sig objects coincide as points, or any point is nan/inf?"""
    rng=np.random.default_rng(seed0)
    import numpy as _np
    for t in range(ntrials):
        ang=_np.sort(rng.random(4)*2*_np.pi)
        P=_np.stack([_np.cos(ang),_np.sin(ang)],axis=1)
        pts=[]
        for x in sig:
            try:
                pts.append(eval_point(x,P))
            except Exception:
                pts.append(None)
        if any(p is None or _np.isnan(p).any() for p in pts):continue
        for i in range(len(pts)):
            for j in range(i+1,len(pts)):
                if _np.linalg.norm(pts[i]-pts[j])<1e-9:return True
    return False


def parse_point_expr(expr):
    """return (op,args) for compound point exprs"""
    m=re.match(r'^(\w+)\((.*)\)$',expr.strip())
    if not m:return (expr.strip(),[])
    return (m.group(1),split_args(m.group(2)))

def coll_forced(sig):
    """construction-forced collinearity: mid(X,Y) with X,Y in sig; or X=2a-b reflection patterns"""
    pts=list(sig)
    for nm in pts:
        op,args=parse_point_expr(nm)
        if op=='mid' and len(args)==2:
            if args[0] in pts and args[1] in pts:return True
    return False

def coll_thirdpoint_trivial(sig,ntrials=5,seed0=999):
    """numeric: any sig point lies exactly on line of other two BY COINCIDENCE with a linearly-forced point.
    catches cl2 garbage-algebra cases: check pairwise barycentric degeneracy — if one point is affine combination
    enforced... simplified: skip, handled by coll_forced for now"""
    return False

if __name__=='__main__':
    # self-test on known theorem: ISL tangent-midpoint in this grammar is not expressible, test simpler: orthocenter collinearity trivial? just test parse
    rng=np.random.default_rng(0)
    ang=np.sort(rng.random(4)*2*np.pi)
    P=np.stack([np.cos(ang),np.sin(ang)],axis=1)
    print('parse tests:')
    for e in ['mid(D,A)','X(AB,CD)','pr(C,tangC)','rfl(B,AC)','cl2(B,BD,O0)','orth(BDA)']:
        print(e,'->',eval_point(e,P))
    for e in ['AB','tangA','L(A,B)','tg(A,O0)']:
        print(e,'->',eval_line(e,P))
    print('c(BDA) ->',eval_circ('c(BDA)',P))
    print('c(Crfl(B,AC)D) pts:',parse_three_points('Crfl(B,AC)D'))
