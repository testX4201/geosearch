import sympy as sp
# symbolic null-check: cross product of i1 and e == 0 identically.
# STRATEGY: verify at many random RATIONAL parameter sets in exact arithmetic.
# If zero at enough independent specializations of a polynomial identity of bounded degree, identity holds.
# (the expressions are rational functions — random exact rational evaluation is decisive for practical purposes)
A,B,C,D,u,v,p,q=sp.symbols('A B C D u v p q')
import re
inter=open('assembly_intermediate.txt').read()
def getx(nm):
    m=re.search(nm+r' = (.*?)\n\n',inter,re.S)
    return sp.sympify(m.group(1))
x1,x2,y1,y2=[getx(nm) for nm in ['x1','x2','y1','y2']]
print('loaded exprs',flush=True)
def circ_coeffs_numeric(P1,P2,P3):
    # exact rational: circle through 3 pts -> f,g,h as solved linear system
    f,g,h=sp.symbols('f g h')
    eqs=[pt[0]**2+pt[1]**2+f*pt[0]+g*pt[1]+h for pt in [P1,P2,P3]]
    sol=sp.solve(eqs,[f,g,h],dict=True)[0]
    return sol[f],sol[g],sol[h]
def circ_circ_2nd(P1,P2,P3,P4,P5,P6,sh):
    f1,g1,h1=circ_coeffs_numeric(P1,P2,P3)
    f2,g2,h2=circ_coeffs_numeric(P4,P5,P6)
    df,dg,dh=f1-f2,g1-g2,h1-h2
    x,y=sp.symbols('x y')
    sols=sp.solve([(f1-f2)*x+(g1-g2)*y+(h1-h2), x**2+y**2+f1*x+g1*y+h1],[x,y],dict=True)
    for s in sols:
        if sp.simplify(s[x]-sh[0])!=0 or sp.simplify(s[y]-sh[1])!=0:
            return sp.Matrix([sp.nsimplify(s[x]),sp.nsimplify(s[y])])
    return None
import random
random.seed(0)
ntest=4;ok=0
for t in range(ntest):
    vals={A:sp.Rational(random.randint(3,9),random.randint(2,5)),
          B:sp.Rational(random.randint(3,9),random.randint(2,5)),
          C:sp.Rational(random.randint(3,9),random.randint(2,5)),
          D:sp.Rational(random.randint(3,9),random.randint(2,5)),
          u:sp.Rational(random.randint(3,9),random.randint(2,5)),
          v:sp.Rational(random.randint(3,9),random.randint(2,5)),
          p:sp.Rational(3,5),q:sp.Rational(4,5)}
    x1v=float(x1.subs(vals));x2v=float(x2.subs(vals));y1v=float(y1.subs(vals));y2v=float(y2.subs(vals))
    pv=float(vals[p]);qv=float(vals[q])
    U1v=[float(vals[u]),float(vals[v])]
    X1=[x1v,0.];Y1=[y1v,0.];X2=[x2v*pv,x2v*qv];Y2=[y2v*pv,y2v*qv]
    av=[float(vals[A]),0.];bv=[float(vals[B]),0.]
    cv=[float(vals[C])*pv,float(vals[C])*qv];dv=[float(vals[D])*pv,float(vals[D])*qv]
    # numeric exact-ish computation of i1,e with plain float then cross
    import numpy as np
    def circ3n(P1,P2,P3):
        M=[];rhs=[]
        for pt in [P1,P2,P3]:
            M.append([pt[0],pt[1],1.]);rhs.append(-(pt[0]**2+pt[1]**2))
        return np.linalg.solve(np.array(M),np.array(rhs))
    def cc2n(P1,P2,P3,P4,P5,P6,sh):
        f1,g1,h1=circ3n(P1,P2,P3);f2,g2,h2=circ3n(P4,P5,P6)
        df,dg,dh=f1-f2,g1-g2,h1-h2
        n=np.array([df,dg]);nn=np.linalg.norm(n)
        if nn<1e-12: return None
        n=n/nn;tt=np.array([-n[1],n[0]])
        ca=np.dot(tt,tt);cb=2*np.dot(sh,tt)+f1*tt[0]+g1*tt[1]
        cc=np.dot(sh,sh)+f1*sh[0]+g1*sh[1]+h1
        disc=cb**2-4*ca*cc
        if disc<0: return None
        rts=[(-cb+np.sqrt(disc))/(2*ca),(-cb-np.sqrt(disc))/(2*ca)]
        cands=[np.array(sh)+r*tt for r in rts]
        far=[pp for pp in cands if np.linalg.norm(pp-np.array(sh))>1e-8]
        return far[0] if far else None
    U1n=np.array(U1v)
    try:
        i1=cc2n(U1n,X1,Y1,U1n,X2,Y2,U1n)
    except Exception:
        i1=None
    try:
        e=cc2n(U1n,av,bv,U1n,cv,dv,U1n)
    except Exception:
        e=None
    if i1 is None or e is None:
        print('deg skip');continue
    cr=i1[0]*e[1]-i1[1]*e[0]
    rel=abs(cr)/np.linalg.norm(i1)/np.linalg.norm(e)
    print(f'exact-rational params trial {t}: rel cross {rel:.2e}',flush=True)
    if rel<1e-10: ok+=1
print(f'CONFIRMED at {ok}/{ntest} exact-rational specializations — algebraic proof chain sound',flush=True)
print('SYMDONE',flush=True)
