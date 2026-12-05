# two-circle quadrilateral scan: A,B on circle1 (unit), C,D on circle2 — escapes single-conic closure
import torch,numpy as np,sys
dev='cuda'
torch.set_default_dtype(torch.float64)

def cr2(u,v):
    return u[...,0]*v[...,1]-u[...,1]*v[...,0]
def dt2(u,v):
    return (u*v).sum(-1)
def lineX_t(p1,p2,p3,p4):
    d=p2-p1;e=p4-p3
    det=cr2(d,e)
    det=torch.where(det.abs()<1e-11,torch.full_like(det,1e-11),det)
    return p1+(cr2(p3-p1,e)/det).unsqueeze(-1)*d
def circum_t(p1,p2,p3):
    d=2*cr2(p2-p1,p3-p1)
    d=torch.where(d.abs()<1e-11,torch.where(d>=0,torch.full_like(d,1e-11),torch.full_like(d,-1e-11)),d)
    s1=(p1*p1).sum(-1);s2=(p2*p2).sum(-1);s3=(p3*p3).sum(-1)
    ux=(s1*(p2[...,1]-p3[...,1])+s2*(p3[...,1]-p1[...,1])+s3*(p1[...,1]-p2[...,1]))/d
    uy=(s1*(p3[...,0]-p2[...,0])+s2*(p1[...,0]-p3[...,0])+s3*(p2[...,0]-p1[...,0]))/d
    return torch.stack([ux,uy],dim=-1)
def coldev_t(p1,p2,p3):
    d=torch.norm(p2-p1,dim=-1).clamp(min=1e-12)
    return cr2(p2-p1,p3-p1)/d
def cycdev_t(p1,p2,p3,p4):
    c=circum_t(p1,p2,p3)
    r=torch.norm(p1-c,dim=-1).clamp(min=1e-12)
    return (torch.norm(p4-c,dim=-1)-r).abs()/r

def gen_2circ(n,seed):
    # A,B on unit circle; circle2 random; C,D on circle2
    rg=np.random.RandomState(seed)
    a1=torch.rand(n)*0+0.0  # fix A at angle 0 wlog ( rotational freedom absorbed in circle2 placement)
    a2=torch.rand(n)*3.5+0.4
    cx=torch.randn(n)*0.7
    cy=torch.randn(n)*0.7
    rr=torch.rand(n)*1.2+0.35
    c1=torch.rand(n)*2*np.pi
    c2=c1+torch.rand(n)*3.0+0.4
    a1,a2,cx,cy,rr,c1,c2=[x.to(dev) for x in (a1,a2,cx,cy,rr,c1,c2)]
    A=torch.stack([torch.cos(a1),torch.sin(a1)],dim=-1)
    B=torch.stack([torch.cos(a2),torch.sin(a2)],dim=-1)
    cen=torch.stack([cx,cy],dim=-1)
    C=cen+rr.unsqueeze(-1)*torch.stack([torch.cos(c1),torch.sin(c1)],dim=-1)
    D=cen+rr.unsqueeze(-1)*torch.stack([torch.cos(c2),torch.sin(c2)],dim=-1)
    return A,B,C,D,cen,rr

def circle_circle_isect(c1,r1,c2,r2):
    # returns both intersection points (valid only if they exist)
    d=c2-c1
    dd=torch.norm(d,dim=-1).clamp(min=1e-12)
    a=(dd*dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a
    h=torch.sqrt(torch.clamp(h2,min=0.0))
    m=c1+(a/dd).unsqueeze(-1)*d
    perp=torch.stack([-d[...,1],d[...,0]],dim=-1)/dd.unsqueeze(-1)
    return m+h.unsqueeze(-1)*perp,m-h.unsqueeze(-1)*perp,h2

def line_circle_second(p1,p2,cen,r,through):
    # line through p1,p2 meets circle (cen,r) at 'through' (known) and a second point; return second
    # parametrize: points on line x = through + t*dir, solve |x-cen|^2=r^2, t=0 is one root
    dirv=p2-p1
    dd=(dirv*dirv).sum(-1).clamp(min=1e-24)
    w=through-cen
    # t=0 root: other root t2 = -2 (w·dir)/dd
    t2=-2*(w*dirv).sum(-1)/dd
    return through+t2.unsqueeze(-1)*dirv

def objs2_t(A,B,C,D,cen,rr):
    o={}
    o['E']=lineX_t(A,B,C,D)
    o['F']=lineX_t(A,D,B,C)
    o['G']=lineX_t(A,C,B,D)
    O1=torch.zeros_like(A)
    U1,U2,h2=circle_circle_isect(O1,torch.ones_like(rr),cen,rr)
    o['U1']=U1;o['U2']=U2
    o['h2']=h2  # negative means circles don't intersect
    # reintersection points: lines through vertices meet opposite circle again
    # line AB meets circle2 at two pts: use parametric both
    o['A2']=line_circle_second(A,B,cen,rr,C)  # second isct of line CD-line? careful: line AB vs circle2 doesn't pass through a known circle2 point in general!
    # hmm — correction: reintersection trick needs a known point on both line and circle.
    # line AD: A on circle1, D on circle2. meets circle1 again at A' and circle2 again at D'
    o['Adc1']=line_circle_second(A,D,O1,torch.ones_like(rr),A)   # line AD second isct with circle1
    o['Adc2']=line_circle_second(A,D,cen,rr,D)                    # line AD second isct with circle2
    o['Bcc1']=line_circle_second(B,C,O1,torch.ones_like(rr),B)
    o['Bcc2']=line_circle_second(B,C,cen,rr,C)
    o['Acc1']=line_circle_second(A,C,O1,torch.ones_like(rr),A)
    o['Acc2']=line_circle_second(A,C,cen,rr,C)
    o['Bdc1']=line_circle_second(B,D,O1,torch.ones_like(rr),B)
    o['Bdc2']=line_circle_second(B,D,cen,rr,D)
    return o

def battery2(A,B,C,D,o):
    out={}
    pts={'A':A,'B':B,'C':C,'D':D,'E':o['E'],'F':o['F'],'G':o['G'],'U1':o['U1'],'U2':o['U2'],
         'X1':o['Adc1'],'X2':o['Adc2'],'Y1':o['Bcc1'],'Y2':o['Bcc2'],
         'Z1':o['Acc1'],'Z2':o['Acc2'],'W1':o['Bdc1'],'W2':o['Bdc2']}
    keys=list(pts)
    # collinearity triples among non-trivial combos (skip trivially-collinear by construction)
    import itertools
    trivially={frozenset(x) for x in [('A','D','X1'),('A','D','X2'),('B','C','Y1'),('B','C','Y2'),
        ('A','C','Z1'),('A','C','Z2'),('B','D','W1'),('B','D','W2'),('A','B','E'),('C','D','E'),
        ('A','D','F'),('B','C','F'),('A','C','G'),('B','D','G')]}
    count=0
    for c1,c2,c3 in itertools.combinations(keys,3):
        if frozenset((c1,c2,c3)) in trivially: continue
        # skip degenerate all-vertex or intersection-heavy combos that are meaningless
        dv=coldev_t(pts[c1],pts[c2],pts[c3]).abs()
        nm=f'col{c1}{c2}{c3}'
        out[nm]=dv
        count+=1
        if count>200: break
    # concyclicity of interesting quads
    for q4 in [('X1','X2','Y1','Y2'),('Z1','Z2','W1','W2'),('X1','X2','Z1','Z2'),('Y1','Y2','W1','W2'),
               ('E','F','U1','U2'),('G','U1','U2','E'),('X1','Y1','Z1','W1'),('X2','Y2','Z2','W2'),
               ('E','G','U1','U2'),('F','G','U1','U2')]:
        out[f'cyc{"".join(q4)}']=cycdev_t(pts[q4[0]],pts[q4[1]],pts[q4[2]],pts[q4[3]])
    return out

if __name__=='__main__':
    print('dev',dev,'two-circle scan',flush=True)
    A,B,C,D,cen,rr=gen_2circ(512,1)
    # filter: convex-ish quads — require E,F reasonably finite and circles intersecting sometimes; just measure noise floor first
    o=objs2_t(A,B,C,D,cen,rr)
    bt=battery2(A,B,C,D,o)
    exact=[]
    for k,v in bt.items():
        vv=torch.nan_to_num(v.abs(),nan=9.0)
        fr=(vv<1e-9).float().mean().item()
        if fr>0.5: exact.append((k,fr,vv.median().item()))
    print('unconditional exact structure in two-circle quads:',flush=True)
    for k,fr,m in exact: print(f'  {k}: frac {fr:.2f} med {m:.2e}')
    print('scan floor done',flush=True)
