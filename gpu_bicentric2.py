"""Bicentric scan v2: incircle objects (incenter, contact points) — the defining structure."""
import torch, math, os as _os
dev='cuda' if torch.cuda.is_available() else 'cpu'
_cd=_os.path.dirname(_os.path.abspath(__file__))
_s=open(_os.path.join(_cd,'gpu_harm3.py')).read()
GUARD=chr(10)+'if '+chr(95)+chr(95)+'name'+chr(95)+chr(95)
exec(_s.split(GUARD)[0])
exec(open(_os.path.join(_cd,'gpu_bicentric.py')).read().split('def main')[0].split('exec(')[0]+'pass') if False else None
# reuse gen_bicentric: exec its def directly
src2=open(_os.path.join(_cd,'gpu_bicentric.py')).read()
g0=src2.find('def gen_bicentric');g1=src2.find('def main')
exec(src2[g0:g1])

def incenter_quad(P):
    # P: Bx4x2 vertices. angle bisector directions at A and B, intersect.
    A,Bm,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    def u(v):return v/v.norm(dim=-1,keepdim=True).clamp_min(1e-9)
    dA=u(Bm-A)+u(D-A)
    dB=u(A-Bm)+u(C-Bm)
    l1=line_pp(A,A+dA)
    l2=line_pp(Bm,Bm+dB)
    return inter_ll(l1,l2)

def build_bicentric_objects(P,L):
    P2,names,anc=build_depth2(P,L)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    I=incenter_quad(P)
    add(I,'I',15)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    ln=['AB','BC','CD','DA','AC','BD']
    for li in range(4):  # contact points on the four SIDES only
        pr=proj(I,L[:,li])
        add(pr,'cont'+ln[li],15)
    # lines through opposite contact points intersecting, contact-center connectors etc — depth via existing scan
    # tangent lines at vertices (as before)
    for i in range(4):
        vt=torch.cat([P[:,i],-torch.ones(P.shape[0],1,device=dev)],-1)
        for j,nm in [(0,'A'),(1,'B'),(2,'C'),(3,'D')]:
            pass
    # also: tangent intersection points of incircle contact chord structure skipped; keep it lean
    P3=torch.stack(objs,dim=1)
    return P3,names,anc

def main():
    import time,pickle
    T0=time.time()
    B=8192
    PB,res=gen_bicentric(B,seed=0)
    print('constraint residual %.2e'%res.item(),flush=True)
    torch.manual_seed(1)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    PG=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    out={}
    for tag,P in [('bicentric',PB),('gen',PG)]:
        L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
        P3,names,anc=build_bicentric_objects(P,L)
        res2=scan_objects(P3,names,anc,B)
        out[tag]={}
        for sig,sh in res2:
            out[tag][sig]=max(out[tag].get(sig,0),sh)
        print(tag,'objects',len(names),'hits',len(out[tag]),'time',time.time()-T0,flush=True)
    hs=out['bicentric'];gs=out['gen']
    only=[(k,v) for k,v in hs.items() if k not in gs]
    print('bicentric-only:',len(only))
    pickle.dump({'only':only,'hs':hs,'gs':gs},open('/tmp/bicentric2.pkl','wb'))
    for k,v in sorted(only,key=lambda x:-x[1])[:40]:
        print('%.2f %s'%(v,k))
main()
