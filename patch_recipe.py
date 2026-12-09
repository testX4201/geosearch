src=open('recipe_scan.py').read()
mirror_code = '''    # depth-2 mirror pairs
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

def main():'''
src=src.replace("    return out\n\ndef main():", mirror_code, 1)

conc_code = '''        # concurrency predicates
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
        print(dn+en,'hits:',len(hits),flush=True)'''
src=src.replace("        print(dn+en,'hits:',len(hits),flush=True)", conc_code, 1)
open('recipe_scan.py','w').write(src)
print('patched ok')
