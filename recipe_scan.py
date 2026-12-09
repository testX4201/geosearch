"""Exact fertile recipe scan for unmined center pairs (D,E)."""
import numpy as np
import sys
from tri_scan import circle3, coll3, colarea, oncir, lineX
from tri_mix_scan import norm_tri
from feur_scan import build_feur_pool

def cc_isect(c1,r1,c2,r2):
    d=c2-c1;dd=np.linalg.norm(d)
    if dd<1e-12: return None
    a=(dd*dd+r1*r1-r2*r2)/(2*dd)
    h2=r1*r1-a*a
    if h2<0: return None
    h=np.sqrt(max(h2,0))
    m=c1+a*d/dd
    perp=np.array([-d[1],d[0]])/dd
    return m+h*perp, m-h*perp

def second_isect(c1,r1,c2,r2,shared):
    r=cc_isect(c1,r1,c2,r2)
    if r is None: return None
    p,q=r
    return q if np.linalg.norm(p-shared)<1e-6 else p

def circle_line_second(c,r,P,Q,through):
    d=Q-P;n=np.linalg.norm(d)
    if n<1e-12: return None
    d=d/n
    foot=P+np.dot(c-P,d)*d
    return 2*foot-through

def build_recipe(A,B,C,D,E,tag=''):
    """returns dict of constructed objects or None"""
    out={}
    cACD=circle3(A,C,D);cABD=circle3(A,B,D)
    cACE=circle3(A,C,E);cABE=circle3(A,B,E)
    if any(x[0] is None for x in (cACD,cABD,cACE,cABE)): return None
    P=circle_line_second(cACD[0],cACD[1],A,B,A)
    Q=circle_line_second(cABD[0],cABD[1],A,C,A)
    R=circle_line_second(cACE[0],cACE[1],A,B,A)
    S=circle_line_second(cABE[0],cABE[1],A,C,A)
    if any(x is None or np.linalg.norm(x)>1e4 for x in (P,Q,R,S)): return None
    out['P']=P;out['Q']=Q;out['R']=R;out['S']=S
    # circumcenters cc(A,P,Q), cc(A,R,S)
    ccAPQ=circle3(A,P,Q);ccARS=circle3(A,R,S)
    Us={'A':A,'D':D,'E':E}
    if ccAPQ[0] is not None: Us['ccAPQ']=ccAPQ[0]
    if ccARS[0] is not None: Us['ccARS']=ccARS[0]
    for un,U in Us.items():
        c1=circle3(U,P,S);c2=circle3(U,Q,R)
        if c1[0] is None or c2[0] is None: continue
        X=second_isect(c1[0],c1[1],c2[0],c2[1],U)
        if X is None or np.linalg.norm(X)>1e4: continue
        key='X'+un
        out[key]=X
        k1c=circle3(R,S,X);k2c=circle3(P,Q,X)
        if k1c[0] is not None: out['K1'+un]=k1c[0]
        if k2c[0] is not None: out['K2'+un]=k2c[0]
        cXPQ=circle3(X,P,Q)
        if cXPQ[0] is not None:
            Y=circle_line_second(cXPQ[0],cXPQ[1],A,X,X)
            if Y is not None and np.linalg.norm(Y)<1e4: out['Y'+un]=Y
    # depth-2 mirror pairs
    for (nm,cen) in (('D',D),('E',E)):
        cPC=circle3(P,C,cen);cQB=circle3(Q,B,cen)
        if cPC[0] is not None:
            Xb=circle_line_second(cPC[0],cPC[1],P,S,P)
            if Xb is not None and np.linalg.norm(Xb)<1e4: out['Xb1'+nm]=Xb
        if cQB[0] is not None:
            Xc=circle_line_second(cQB[0],cQB[1],Q,R,Q)
            if Xc is not None and np.linalg.norm(Xc)<1e4: out['Xc1'+nm]=Xc
        cBC=circle3(cen,B,C)
        cPR=circle3(cen,P,R);cQS=circle3(cen,Q,S)
        if cBC[0] is not None and cPR[0] is not None:
            Xb=second_isect(cBC[0],cBC[1],cPR[0],cPR[1],cen)
            if Xb is not None and np.linalg.norm(Xb)<1e4: out['Xb2'+nm]=Xb
        if cBC[0] is not None and cQS[0] is not None:
            Xc=second_isect(cBC[0],cBC[1],cQS[0],cQS[1],cen)
            if Xc is not None and np.linalg.norm(Xc)<1e4: out['Xc2'+nm]=Xc
    return out

def concur(p1,p2,p3,p4,p5,p6):
    X=lineX(p1,p2,p3,p4)
    if X is None: return 1e9
    return coll3(X,p5,p6)

def main():
    rng=np.random.RandomState(17)
    pairs=[('I','G'),('G','I'),('I','K'),('K','I'),('H','K'),('K','H'),('O','K'),('K','O'),('I','N'),('N','I'),('H','I'),('I','H'),('H','G'),('G','H'),('H','O'),('O','H'),('O','I'),('I','O')]
    worlds=[]
    tries=0
    while len(worlds)<5 and tries<300:
        tries+=1
        q=norm_tri(rng)
        p=build_feur_pool(*q)
        if p is None or len(p)<20: continue
        worlds.append((q,p))
    print('worlds:',len(worlds),flush=True)
    for dn,en in pairs:
        # build in all worlds
        bs=[]
        for q,p in worlds:
            if dn not in p or en not in p: break
            b=build_recipe(q[0],q[1],q[2],p[dn],p[en])
            if b is None or len(b)<8: break
            bs.append((q,p,b))
        else:
            pass
        if len(bs)<len(worlds):
            print(dn+en,'build incomplete',len(bs),flush=True)
            continue
        # predicate scans
        hits=[]
        b0=bs[0][2];p0=bs[0][1]
        D0=p0[dn];E0=p0[en];A0=bs[0][0][0]
        keys0=sorted(b0)
        # collinearity (A,D,Ki),(A,E,Ki)
        for un in ('A','D','E','ccAPQ','ccARS'):
            for kk in ('K1'+un,'K2'+un):
                if kk not in b0: continue
                for center,nm in ((D0,dn),(E0,en)):
                    if coll3(A0,center,b0[kk])<1e-8:
                        ok=True
                        for q,p,b in bs[1:]:
                            cc=p[dn] if nm==dn else p[en]
                            if kk not in b or coll3(q[0],cc,b[kk])>1e-7: ok=False;break
                        if ok: hits.append(('coll A-%s-%s'%(nm,kk)))
        # concyc (E,P,Q,X),(D,R,S,X)
        for un in ('A','D','E','ccAPQ','ccARS'):
            xk='X'+un
            if xk not in b0: continue
            for cn,nm in ((E0,en),(D0,dn)):
                q4=(nm,'P','Q',xk) if nm==en else (nm,'R','S',xk)
                pts=[cn,b0['P' if nm==en else 'R'],b0['Q' if nm==en else 'S'],b0[xk]]
                c0v,r0v=circle3(pts[0],pts[1],pts[2])
                if c0v[0] is not None and oncir(pts[3],c0v[0],c0v[1] if False else c0v[1])<1e-8:
                    ok=True
                    for q,p,b in bs[1:]:
                        cc=p[en] if nm==en else p[dn]
                        if xk not in b: ok=False;break
                        pp2=[cc,b['P' if nm==en else 'R'],b['Q' if nm==en else 'S'],b[xk]]
                        cw,rw=circle3(pp2[0],pp2[1],pp2[2])
                        if cw is None or oncir(pp2[3],cw,rw)>1e-7: ok=False;break
                    if ok: hits.append(('concyc %s-%s-%s-%s'%q4))
        # perpendicularity (D Ki, AE), (E Y, BC)
        def perp(v1,v2): return abs(v1@v2)/(np.linalg.norm(v1)*np.linalg.norm(v2)+1e-30)
        for un in ('A','D','E','ccAPQ','ccARS'):
            for kk in ('K1'+un,'K2'+un):
                if kk not in b0: continue
                v=b0[kk]-D0;w=E0-A0
                if perp(v,w)<1e-7:
                    ok=True
                    for q,p,b in bs[1:]:
                        if kk not in b: ok=False;break
                        v2=b[kk]-p[dn];w2=p[en]-q[0]
                        if perp(v2,w2)>1e-6: ok=False;break
                    if ok: hits.append(('perp %s%s _ A%s'%(dn,kk,en)))
            yk='Y'+un
            if yk in b0:
                v=E0-b0[yk];w=bs[0][0][2]-bs[0][0][1]
                if perp(v,w)<1e-7:
                    ok=True
                    for q,p,b in bs[1:]:
                        if yk not in b: ok=False;break
                        if perp(p[en]-b[yk],q[2]-q[1])>1e-6: ok=False;break
                    if ok: hits.append(('perp %s%s _ BC'%(en,yk)))
        # concurrency predicates
        B0=bs[0][0][1];C0=bs[0][0][2]
        for nm,cn in (('D',dn),('E',en)):
            for suf in ('1','2'):
                xbk='Xb'+suf+nm;xck='Xc'+suf+nm
                if xbk in b0 and xck in b0:
                    cen0=D0 if nm=='D' else E0
                    if concur(A0,cen0,B0,b0[xck],C0,b0[xbk])<1e-8:
                        ok=True
                        for q,p,b in bs[1:]:
                            if xbk not in b or xck not in b: ok=False;break
                            cc2=p[dn] if nm=='D' else p[en]
                            if concur(q[0],cc2,q[1],b[xck],q[2],b[xbk])>1e-7: ok=False;break
                        if ok: hits.append(('concur A%s-B%s-C%s'%(nm,xck,xbk)))
                    if concur(B0,C0,b0['P'],b0[xck],b0['Q'],b0[xbk])<1e-8:
                        ok=True
                        for q,p,b in bs[1:]:
                            if xbk not in b or xck not in b: ok=False;break
                            if concur(q[1],q[2],b['P'],b[xck],b['Q'],b[xbk])>1e-7: ok=False;break
                        if ok: hits.append(('concur BC-P%s-Q%s'%(xck,xbk)))
                    for nm2 in ('D','E'):
                        cc0=D0 if nm2=='D' else E0
                        if coll3(cc0,b0[xbk],b0[xck])<1e-8:
                            ok=True
                            for q,p,b in bs[1:]:
                                if xbk not in b or xck not in b: ok=False;break
                                cc3=p[dn] if nm2=='D' else p[en]
                                if coll3(cc3,b[xbk],b[xck])>1e-7: ok=False;break
                            if ok: hits.append(('coll %s-%s-%s'%(nm2,xbk,xck)))
        print(dn+en,'hits:',len(hits),flush=True)
        for h in hits: print(' HIT',dn,en,h,flush=True)

if __name__=='__main__':
    main()
