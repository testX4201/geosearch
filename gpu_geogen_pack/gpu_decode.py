import torch,numpy as np
surv=torch.load('/tmp/gpu_survivors.pt',weights_only=False)
OPN=['inter','mid','ortho','incen','centr','proj','refl','ccen','secinter']
LN={0:'AB',1:'BC',2:'CD',3:'DA',4:'AC',5:'BD'}
def pn(i):return 'ABCD'[i] if i<4 else 'P%d'%i
def ln(i):return LN.get(i,'L%d'%i)
def decode(h):
    kind,bi,idx,err,prog=h
    seed,ops,pargs,largs,lj=prog
    lines=[]
    T=len(ops)
    for step in range(T):
        cur_n=4+step;cur_nl=6+step
        op=int(ops[step])
        i1,i2,i3=[int(x)%cur_n for x in pargs[step]]
        l1i,l2i=[int(x)%cur_nl for x in largs[step]]
        if op==0:d='intersect(%s,%s)'%(ln(l1i),ln(l2i))
        elif op==1:d='midpoint(%s,%s)'%(pn(i1),pn(i2))
        elif op==2:d='orthocenter(%s%s%s)'%(pn(i1),pn(i2),pn(i3))
        elif op==3:d='incenter(%s%s%s)'%(pn(i1),pn(i2),pn(i3))
        elif op==4:d='centroid(%s%s%s)'%(pn(i1),pn(i2),pn(i3))
        elif op==5:d='proj(%s,%s)'%(pn(i1),ln(l1i))
        elif op==6:d='reflect(%s,%s)'%(pn(i1),ln(l1i))
        elif op==7:d='circumcenter(%s%s%s)'%(pn(i1),pn(i2),pn(i3))
        elif op==8:d='secinter(line %s%s,circ %s%s%s)'%(pn(i1),pn(i2),pn(i1),pn(i2),pn(i3))
        lines.append('%s = %s'%(pn(4+step),d))
        j1,j2=[int(x)%(cur_n+1) for x in lj[step]]
        lines.append('%s = line(%s,%s)'%(ln(6+step),pn(j1),pn(j2)))
    return lines
# dedupe by (kind,idx, decoded construction multiset)
seen={}
out=[]
for e,h in surv:
    ds=decode(h)
    key=(h[0],h[2],tuple(sorted(ds)))
    if key in seen:continue
    seen[key]=1
    out.append((e,h,ds))
print('unique logical survivors:',len(out))
f=open('/tmp/gpu_decoded.txt','w')
for n,(e,h,ds) in enumerate(out):
    f.write('\n===== candidate %d (fp64 err %.1e) =====\n'%(n,e))
    f.write('\n'.join(ds))
    f.write('\n  >> COLLINEAR: %s %s %s\n'%(h[2][0],h[2][1],h[2][2]))
    f.write('  (points by index: %s)\n'%' '.join(pn(i) for i in h[2]))
f.close()
print('written /tmp/gpu_decoded.txt')
