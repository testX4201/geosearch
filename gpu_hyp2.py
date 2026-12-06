import torch,numpy as np,time
dev='cuda'
from gpu_hyp import lineX_t,circum_t,orthoc,objects_ncq
def circ2_second(c1,r1,c2,r2,shared):
    # second intersection of two circles given one shared point
    d=c2-c1
    dd=torch.norm(d,dim=-1).clamp(min=1e-12)
    a=(dd*dd+r1*r1-r2*r2)/(2*dd)
    h2=(r1*r1-a*a).clamp(min=1e-12)
    h=torch.sqrt(h2)
    m=c1+(a/dd).unsqueeze(-1)*d
    perp=torch.stack([-d[...,1],d[...,0]],-1)/dd.unsqueeze(-1)
    # choose the intersection that is NOT 'shared'
    i1=m+h.unsqueeze(-1)*perp
    i2=m-h.unsqueeze(-1)*perp
    pick=(torch.norm(i1-shared,dim=-1)<torch.norm(i2-shared,dim=-1)).float().unsqueeze(-1)
    return i2*pick+i1*(1-pick)
def objects_ncq2(A,B,C,D):
    O=objects_ncq(A,B,C,D)
    E=O['E'];F=O['F']
    # Miquel point of complete quadrilateral (lines AB,BC,CD,DA): circles BCE and ABF hmm — standard: circles through (E,B,C) hmm — hmm — use triangles (E,B,C)?? careful: lines AB,BC,CD: pairwise iscts B=AB·BC,C=BC·CD,E=AB·CD → circle BCE. lines AB,BC,DA: A=AB·DA? hmm — AB∩DA=A, BC∩DA=F, AB∩BC=B → circle ABF. second isct of circles BCE,ABF = Miquel M
    cA=circum_t(B,C,E);rA=torch.norm(B-cA,dim=-1)
    cB=circum_t(A,B,F);rB=torch.norm(A-cB,dim=-1)
    M=circ2_second(cA,rA,cB,rB,B)
    O['M']=M
    # spiral centers: center sending AB→CD lies on circles through intersection points — standard: center S of spiral sim sending A→C,B→D is second isct of circles (G,A,B)?? hmm — use: spiral center sending AB to CD: lies at intersection of circles (E? ...) — simpler known: spiral center S1 sending segment AC to BD lies on circles through (A,B,X) hmm — skip precise, approximate via: spiral center of AB→CD = second isct of circles (P,A,C),(P,B,D) hmm — hmm — standard theorem: center of spiral similarity sending A→C and B→D is the Miquel point of the complete quadrilateral — ALREADY M-ish. add instead: midpoint of EF and diagonal triangle points
    O['mEF']=(E+F)/2
    O['mEG']=(E+O['G'])/2
    O['mFG']=(F+O['G'])/2
    # feet of altitudes in main triangles? add orthocenters of diagonal-ish triangles EFG hmm
    O['hEFG']=orthoc(E,F,O['G'])
    O['oEFG']=circum_t(E,F,O['G'])
    return O
def scan_hyp2(nbatch=2048,nb=100,seed0=0):
    from itertools import combinations
    torch.manual_seed(seed0)
    hits={};t0=time.time()
    for b in range(nb):
        pts=torch.rand(nbatch,4,2,device=dev)*2-1
        A,B,C,D=pts[:,0],pts[:,1],pts[:,2],pts[:,3]
        O=objects_ncq2(A,B,C,D)
        names=sorted(O.keys())
        P=torch.stack([O[k] for k in names],1)
        K=len(names)
        combos0=list(combinations(range(K),5))
        COLL=[{'A','B','E'},{'C','D','E'},{'A','D','F'},{'B','C','F'},{'A','C','G'},{'B','D','G'},
              {'A','B','mAB'},{'C','D','mCD'},{'A','C','mAC'},{'B','D','mBD'},{'A','D','mAD'},{'B','C','mBC'},
              {'mAC','mBD','mEF'},{'E','F','mEF'},{'E','G','mEG'},{'F','G','mFG'}]
        ORTH=[{'A','B','C','hABC'},{'A','B','D','hABD'},{'A','C','D','hACD'},{'B','C','D','hBCD'}]
        def okcomb(comb):
            ns={names[i] for i in comb}
            for cl in COLL:
                if len(ns&cl)>=3: return False
            for o_ in ORTH:
                if len(ns&o_)>=4: return False
            return True
        combos=[c for c in combos0 if okcomb(c)]
        nc=len(combos)
        arr=torch.zeros(nbatch,nc,device=dev)
        for c0 in range(0,nc,48):
            ch=combos[c0:c0+48]
            cidx=torch.tensor(ch,device=dev)
            sel=P[:,cidx,:]
            x=sel[...,0];y=sel[...,1]
            Mm=torch.stack([x*x-y*y,x*y,x,y,torch.ones_like(x)],-1)
            rn=torch.norm(Mm,dim=-1,keepdim=True).clamp(min=1e-12)
            detv=torch.linalg.det(Mm/rn)
            arr[:,c0:c0+48]=detv.abs()
            del sel,Mm,detv
        ex=(arr<1e-7).float().mean(0)
        for ci in range(nc):
            hits[ci]=hits.get(ci,0.0)+ex[ci].item()
        if b%20==0:
            print('b',b,'nc',nc,'rate',nbatch/(time.time()-t0+1e-9),flush=True)
            rk=sorted(hits.items(),key=lambda kv:-kv[1])[:10]
            for ci,sc in rk: print('  partial frac',round(sc/(b+1),2),tuple(names[i] for i in combos[ci]),flush=True)
    print('HYPDONE2')
    for ci,sc in sorted(hits.items(),key=lambda kv:-kv[1])[:40]:
        print(f'frac {sc/nb:.2f}', tuple(names[i] for i in combos[ci]))
if __name__=='__main__':
    scan_hyp2()
