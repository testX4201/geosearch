"""Parse miner logs and necessity-test vertex/metric/concurrency hits."""
import sys,ast,re,warnings
warnings.filterwarnings('ignore')
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
import numpy as np
from itertools import combinations
from gpuvalidate import solve_family
from miner3 import line_coeffs,buildX,circle3,coll3
VALL='ABCDEF'

def pt(P,x): return P[VALL[:len(P)].index(x)]
def L(P,s): return np.linalg.norm(pt(P,s[0])-pt(P,s[1]))
def vv(P,s): return pt(P,s[0])-pt(P,s[1])
def anglecos(P,t):
    b=VALL[:len(P)].index(t[1]);v1=pt(P,t[0])-P[VALL[:len(P)].index(t[1])];v2=pt(P,t[2])-P[VALL[:len(P)].index(t[1])]
    return (v1@v2)/np.sqrt((v1@v1)*(v2@v2))
def line_named(P,nm):
    V=VALL[:len(P)]
    if nm.startswith('g'):
        v=nm[1];iv=V.index(v);q=pt(P,v)
        u1=pt(P,V[(iv-1)%len(P)])-q;u2=pt(P,V[(iv+1)%len(P)])-q
        u1=u1/np.linalg.norm(u1);u2=u2/np.linalg.norm(u2);d=u1+u2
        if np.linalg.norm(d)<1e-12:d=np.array([-u1[1],u1[0]])
        return line_coeffs(q,q+d)
    if nm.startswith('p'):
        v=nm[1];ss=nm[2:];q=pt(P,v);d=pt(P,ss[1])-pt(P,ss[0]);pd=np.array([-d[1],d[0]])
        return line_coeffs(q,q+pd)
    return line_coeffs(pt(P,nm[0]),pt(P,nm[1]))
def scan_objects(P):
    objs=buildX(P,len(P))[0].copy()
    objs['I']=np.zeros(2)  # tangential-lane incenter; unused by generic hits
    V=VALL[:len(P)]
    # tangential-lane side touchpoints: feet from the unit-incircle center I=(0,0) to sides
    for i in range(len(P)):
        a=P[i];b=P[(i+1)%len(P)]
        ab=b-a;den=ab@ab
        if den>1e-12:
            t=a-ab*((a@ab)/den)
            objs['t'+V[i]+V[(i+1)%len(P)]]=t
    # mixed-lane cyclic-quadruple circumcenters OABCD etc (center through first three,
    # which equals the fourth's circumcenter when the input cyc4 condition holds)
    for ids in combinations(range(len(P)),4):
        nm='O'+''.join(V[i] for i in ids)
        try:
            cc,r=circle3(P[ids[0]],P[ids[1]],P[ids[2]])
            if cc is not None:objs[nm]=cc
        except Exception:pass
    return objs

def target_res(P,h):
    typ=h[0]
    if typ=='vpara':return abs(np.cross(vv(P,h[1]),vv(P,h[2])))
    if typ=='vperp':return abs(vv(P,h[1])@vv(P,h[2]))
    if typ in ('veq','eq'):return abs(L(P,h[1])**2-L(P,h[2])**2)
    if typ=='vang':return abs(anglecos(P,h[1])-anglecos(P,h[2]))
    if typ=='vprod':return abs(L(P,h[1][0])*L(P,h[1][1])-L(P,h[2][0])*L(P,h[2][1]))
    if typ=='vcoll':
        ids=[VALL[:len(P)].index(x) for x in h[1]]
        a,b,c=P[ids[0]],P[ids[1]],P[ids[2]]
        return abs(np.cross(b-a,c-a))/max(1e-9,np.linalg.norm(b-a))
    if typ=='vareasum':
        def sar(t):
            a,b,c=[pt(P,x) for x in t]
            return np.cross(b-a,c-a)/2
        return abs(sar(h[1][0])+sar(h[1][1])-sar(h[2][0])-sar(h[2][1]))
    if typ=='vmid':
        a=pt(P,h[1][0]);b=pt(P,h[1][1]);c=pt(P,h[1][2])
        return np.linalg.norm(a-(b+c)/2)
    if typ=='vsum':return abs(L(P,h[1][0])+L(P,h[1][1])-L(P,h[2][0])-L(P,h[2][1]))
    if typ=='vprod3':return abs(L(P,h[1][0])*L(P,h[1][1])*L(P,h[1][2])-L(P,h[2][0])*L(P,h[2][1])*L(P,h[2][2]))
    if typ=='vptol':return abs(L(P,h[1][0])*L(P,h[1][1])+L(P,h[2][0])*L(P,h[2][1])-L(P,h[3][0])*L(P,h[3][1]))
    if typ=='vconcyc4':
        mat=[]
        for x in h[1]:
            p=pt(P,x);mat.append([p[0],p[1],p@p,1.0])
        return abs(np.linalg.det(np.array(mat)))
    if typ=='varea':
        def ar(t):
            a,b,c=[pt(P,x) for x in t]
            return abs(np.cross(b-a,c-a))/2
        return abs(ar(h[1])-ar(h[2]))
    if typ=='tcoll':
        objs=scan_objects(P)
        try:x1=objs[h[1].split(',')[0]];x2=objs[h[1].split(',')[1]]
        except Exception:return 999.0
        return abs(coll3(x1,x2,pt(P,h[2])))
    if typ=='tconcyc':
        objs=scan_objects(P)
        try:x1=objs[h[1].split(',')[0]];x2=objs[h[1].split(',')[1]]
        except Exception:return 999.0
        cc,r=circle3(x1,x2,pt(P,h[2][0]))
        if cc is None:return 999.0
        return abs(np.linalg.norm(pt(P,h[2][1])-cc)-r)
    if typ=='concr':
        ls=[line_named(P,x) for x in h[1:]]
        if any(x is None for x in ls):return 999.0
        cr=np.cross(ls[0],ls[1])
        if abs(cr[2])<1e-10:return 999.0
        x=cr[:2]/cr[2]
        if np.linalg.norm(x)>100:return 999.0
        return abs(ls[2][0]*x[0]+ls[2][1]*x[1]+ls[2][2])
    if typ=='pencil':
        ls=[line_named(P,x) for x in h[1].split(',')]
        if any(x is None for x in ls):return 999.0
        cr=np.cross(ls[0],ls[1])
        if abs(cr[2])<1e-10:return 999.0
        x=cr[:2]/cr[2]
        if np.linalg.norm(x)>100:return 999.0
        return max(abs(l[0]*x[0]+l[1]*x[1]+l[2]) for l in ls)
    if typ=='linecoin':
        ls=[line_named(P,x) for x in h[1].split(',')]
        if any(x is None for x in ls):return 999.0
        out=0.0
        for i in range(len(ls)):
            for j in range(i+1,len(ls)):
                out=max(out,min(np.abs(ls[i]-ls[j]).max(),np.abs(ls[i]+ls[j]).max()))
        return out
    if typ in ('perp','para') and ',' in h[1]:
        objs=scan_objects(P)
        try:x1=objs[h[1].split(',')[0]];x2=objs[h[1].split(',')[1]]
        except Exception:return 999.0
        u=x2-x1;w=vv(P,h[2])
        return abs(np.cross(u,w)) if typ=='para' else abs(u@w)
    if typ=='mid':
        objs=scan_objects(P)
        try:x=objs[h[1]]
        except Exception:return 999.0
        return np.linalg.norm(x-(pt(P,h[2][0])+pt(P,h[2][1]))/2)
    if typ=='on':
        objs=scan_objects(P)
        try:x=objs[h[1]]
        except Exception:return 999.0
        a=pt(P,h[2][0]);b=pt(P,h[2][1])
        return abs(coll3(a,b,x))
    if typ=='xoncirc':
        objs=scan_objects(P)
        try:x=objs[h[1]]
        except Exception:return 999.0
        cc,r=circle3(pt(P,h[2][0]),pt(P,h[2][1]),pt(P,h[2][2]))
        if cc is None:return 999.0
        return abs(np.linalg.norm(x-cc)-r)
    if typ=='concyc':
        objs=scan_objects(P)
        try:x1=objs[h[1].split(',')[0]];x2=objs[h[1].split(',')[1]]
        except Exception:return 999.0
        cc,r=circle3(pt(P,h[2][0]),pt(P,h[2][1]),x1)
        if cc is None:return 999.0
        return abs(np.linalg.norm(x2-cc)-r)
    if typ=='coll3':
        objs=scan_objects(P)
        try:xx=[objs[x] for x in h[1:]]
        except Exception:return 999.0
        return abs(coll3(xx[0],xx[1],xx[2]))
    raise ValueError('unsupported '+typ)

def parse_logs(files):
    fams={}
    for fn in files:
        cur=None;n=5
        for line in open(fn,errors='ignore'):
            line=line.strip()
            if ' CONDS ' in line:
                try:
                    parts=line.split(' CONDS ',1)
                    pre=parts[0];n=int(re.search(r'-n(\d+)',pre).group(1))
                    conds=ast.literal_eval(parts[1].split(' VHITS ')[0])
                    cur=(fn,pre.strip(),conds,n,[])
                    fams[(fn,pre.strip())]=cur
                except Exception:cur=None
            elif cur and line.startswith(('VHIT','AHIT')):
                try:
                    h=ast.literal_eval(line.split(None,2)[2])
                    if h[0] in ('vpara','vperp','veq','vang','vprod','pencil','linecoin'):cur[4].append(h)
                except Exception:pass
            elif cur and line.startswith('OHIT'):
                try:
                    h=ast.literal_eval(line.split(None,2)[2])
                    cur[4].append(h)
                except Exception:pass
    return list(fams.values())

def test_family(fn,tag,conds,n,hits,maxfam=20):
    # prioritize small hit sets and concurrency
    out=[]
    inst=solve_family(conds,n,seed=abs(hash(tag))%900+3,batch=700,need=5)
    if len(inst)<4:return []
    for h in hits[:8]:
        fullmax=max(target_res(P,h) for P in inst)
        if fullmax>1e-8:continue
        nec=[];unnec=[]
        for k,c in enumerate(conds):
            sub=[x for j,x in enumerate(conds) if j!=k]
            vals=[]
            for sd in range(311+37*k,315+37*k):
                z=solve_family(sub,n,sd,batch=640,need=2)
                vals += [target_res(P,h) for P in z[:2]]
                if len(vals)>=3:break
            if vals and max(vals)<1e-8:unnec.append(k)
            elif vals:nec.append((k,max(vals)))
            else:nec.append((k,None))
        status='PROMISING' if not unnec else 'dead-unnec'+str(unnec)
        out.append((status,tag,conds,h,nec))
    return out

def main(files):
    fams=parse_logs(files)
    print('parsed families',len(fams))
    allout=[]
    for x in fams:
        try:allout += test_family(*x)
        except Exception as e:print('ERR',x[1],repr(e))
    for row in allout:
        print('\n',row[0],row[1])
        print(' conds',row[2])
        print(' hit',row[3])
        print(' nec',row[4])
if __name__=='__main__':main(sys.argv[1:])
