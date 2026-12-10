import sys,numpy as np,mpmath as mp
sys.path.insert(0,'/home/ubuntu/repos/geosearch')
mp.mp.dps=70
import lanevalidate
V='ABCDEF';ix={v:i for i,v in enumerate(V)}
conds=[('cyc4','ABCD'),('cyc4','ABCE'),('ang','CDE','DAF')]
target=('prod','AC','BE','AE','CD')

def mpv(x,y):return mp.matrix([x,y])
def tpoints(z):
    ws=[mp.mpf(1)]+[mp.exp(x) for x in z]
    ss=sum(ws);gaps=[w/ss*2*mp.pi for w in ws]
    th=[mp.mpf(0)]
    for g in gaps[:-1]:th.append(th[-1]+g)
    out=[]
    for i in range(6):
        t1=th[(i-1)%6];t2=th[i]
        n1=mpv(mp.cos(t1),mp.sin(t1));n2=mpv(mp.cos(t2),mp.sin(t2))
        det=n1[0]*n2[1]-n1[1]*n2[0]
        # solve [n1;n2] p = [1;1]
        x=(n2[1]-n1[1])/det;y=(n1[0]-n2[0])/det
        out.append(mpv(x,y))
    return out,gaps

def recover_z(P):
    th=[]
    for i in range(6):
        a=P[i];b=P[(i+1)%6];v=b-a
        # unit normal n with n.x=1; two choices, select positive constant
        n1=mpv(-v[1],v[0]);nn=mp.sqrt(n1[0]**2+n1[1]**2);n1=n1/nn
        c=n1[0]*a[0]+n1[1]*a[1]
        if c<0:n1=-n1;c=-c
        th.append(mp.atan2(n1[1],n1[0]))
    # unwrap increasing
    for i in range(1,6):
        while th[i]<=th[i-1]:th[i]+=2*mp.pi
    gaps=[]
    for i in range(6):
        j=(i+1)%6;t2=th[j]+(2*mp.pi if j==0 else 0);gaps.append(t2-th[i])
    return [mp.log(gaps[i]/gaps[0]) for i in range(1,6)]

def dist(A,B):return mp.sqrt((A[0]-B[0])**2+(A[1]-B[1])**2)
def ang(t,P):
    a=P[ix[t[0]]];b=P[ix[t[1]]];c=P[ix[t[2]]]
    u=a-b;v=c-b
    return (u[0]*v[0]+u[1]*v[1])/mp.sqrt((u[0]**2+u[1]**2)*(v[0]**2+v[1]**2))
def cyc4res(P,q):
    rows=[]
    for ch in q:
        x,y=P[ix[ch]];rows.append([x,y,x*x+y*y,1])
    return mp.det(mp.matrix(rows))
def resid_z(z):
    P,g=tpoints(z);rs=[]
    for c in conds:
        if c[0]=='cyc4':rs.append(cyc4res(P,c[1]))
        elif c[0]=='ang':rs.append(ang(c[1],P)-ang(c[2],P))
        elif c[0]=='prod':rs.append(dist(P[ix[c[1][0]]],P[ix[c[1][1]]])*dist(P[ix[c[2][0]]],P[ix[c[2][1]]])-dist(P[ix[c[3][0]]],P[ix[c[3][1]]])*dist(P[ix[c[4][0]]],P[ix[c[4][1]]]))
    return mp.matrix(rs)
def refine(z):
    z=mp.matrix(z)
    for it in range(30):
        r=resid_z(z)
        if max(abs(x) for x in r)<mp.mpf('1e-55'):break
        eps=mp.mpf('1e-28');J=mp.zeros(len(r),5)
        for j in range(5):
            zz=z.copy();zz[j]+=eps
            rr=resid_z(zz)
            for i in range(len(r)):J[i,j]=(rr[i]-r[i])/eps
        M=J*J.T
        try:step=J.T*mp.lu_solve(M,r)
        except Exception:return z,False
        z=z-step
    return z,max(abs(x) for x in resid_z(z))<mp.mpf('1e-50')
def evalprod(P,t):
    return dist(P[ix[t[1][0]]],P[ix[t[1][1]]])*dist(P[ix[t[2][0]]],P[ix[t[2][1]]])-dist(P[ix[t[3][0]]],P[ix[t[3][1]]])*dist(P[ix[t[4][0]]],P[ix[t[4][1]]])
fs=lanevalidate.solve_mixed(conds,6,seed=777,batch=768,need=4)
print('double n',len(fs))
for k,P0 in enumerate(fs):
    Pm=[mpv(mp.mpf(str(x)),mp.mpf(str(y))) for x,y in P0]
    z0=recover_z(Pm)
    z,ok=refine(z0)
    P,g=tpoints(z)
    rr=resid_z(z);tr=evalprod(P,target)
    print('inst',k,'ok',ok,'maxres',mp.nstr(max(abs(x) for x in rr),5),'target',mp.nstr(abs(tr),5),'gaps',[mp.nstr(x,8) for x in g])
