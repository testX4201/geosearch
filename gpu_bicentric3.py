"""Bicentric scan v3: second-generation incircle objects — circumcenters of incenter triangles,
contact-chord intersections, incenter-line second intersections. Hour-scale exhaustive scan."""
import torch, math, os as _os, time, pickle, itertools
dev='cuda' if torch.cuda.is_available() else 'cpu'
_cd=_os.path.dirname(_os.path.abspath(__file__))
_s=open(_os.path.join(_cd,'gpu_exhaustive.py')).read()
exec(_s.split(chr(10)+'def main')[0])



def build_v3_objects(P,L):
    P2,names,anc=build_bicentric_objects(P,L)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    idx={nm:i for i,nm in enumerate(names)}
    A,B,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    I=incenter_quad(P)
    # face incenters (already in depth2 as incen(XYZ)) — second generation: circumcenters of (vertex pair + incenter) triangles
    opp={'A':'BCD','B':'ACD','C':'ABD','D':'ABC'}
    for v in 'ABCD':
        va='ABCD'.index(v)
        fi=idx.get('incen('+opp[v]+')')
        if fi is None:continue
        Io=P2[:,fi]
        # circumcenter of triangle (v, incenter-of-opposite, adjacent vertex) — pick two neighbors
        for u in 'ABCD':
            if u==v:continue
            ua='ABCD'.index(u)
            cc,_=circ3(P[:,va],P[:,ua],Io)
            add(cc,'cc(%s%s,i%s)'%(v,u,v),15)
    # intersections of lines connecting face incenters
    prs=[('A','C'),('B','D')]
    for v1,v2 in prs:
        i1=idx.get('incen('+opp[v1]+')');i2=idx.get('incen('+opp[v2]+')')
        if i1 is None or i2 is None:continue
        li=line_pp(P2[:,i1],P2[:,i2])
        # intersect with diagonals
        for lix,nm in [(4,'AC'),(5,'BD')]:
            add(inter_ll(li,L[:,lix]),'xi(%s%s.%s)'%(v1,v2,nm),15)
    # contact chord intersections: contAB-contCD line ∩ contBC-contDA line
    c1=idx.get('contAB');c2=idx.get('contCD');c3=idx.get('contBC');c4=idx.get('contDA')
    if all(x is not None for x in (c1,c2,c3,c4)):
        l1=line_pp(P2[:,c1],P2[:,c2]);l2=line_pp(P2[:,c3],P2[:,c4])
        add(inter_ll(l1,l2),'contX',15)
    P3=torch.stack(objs,dim=1)
    return P3,names,anc




def main():
    T0=time.time()
    B=8192
    vidx=[(0,1),(1,2),(2,3),(3,0),(0,2),(1,3)]
    fams={}
    PB,_=gen_bicentric(B,seed=0)
    fams['bicentric']=PB
    torch.manual_seed(1)
    ang=torch.sort(torch.rand(B,4,device=dev)*6.283185307,dim=1).values
    fams['gen']=torch.stack([torch.cos(ang),torch.sin(ang)],dim=-1)
    out={}
    for tag,P in fams.items():
        L=torch.stack([line_pp(P[:,i],P[:,j]) for i,j in vidx],dim=1)
        P3,names,anc=build_v3_objects(P,L)
        res=scan_exhaustive(P3,names,anc,B,tag=tag)
        out[tag]={}
        for sig,sh in res:
            out[tag][sig]=max(out[tag].get(sig,0),sh)
        pickle.dump(out,open('/tmp/v3scan_partial.pkl','wb'))
        print(tag,'objects',len(names),'hits',len(out[tag]),'time',time.time()-T0,flush=True)
    pickle.dump(out,open('/tmp/v3scan_final.pkl','wb'))
    hs=out['bicentric'];gs=out['gen']
    only=[(k,v) for k,v in hs.items() if k not in gs]
    print('bicentric-v3-only:',len(only))
    for k,v in sorted(only,key=lambda x:-x[1])[:50]:
        print('%.2f %s'%(v,k))
main()
