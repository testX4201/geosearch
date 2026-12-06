import sympy as sp
import random
# reload pieces quickly by re-running assembly in-process but substituting random numeric params
exec(open('proof_assembly.py').read().split("print('computing x1")[0])
from sympy.parsing.sympy_parser import parse_expr
ls={'A':A,'B':B,'C':C,'D':D,'u':u,'v':v,'p':p,'q':q}
Iraw=open('assembly_I.txt').read()
# parse Matrix string
import re
m=re.search(r'Matrix\(\[\[(.*?)\],\s*\[(.*?)\]\]\)',Iraw,re.S)
I=sp.Matrix([parse_expr(m.group(1),local_dict=ls),parse_expr(m.group(2),local_dict=ls)])
import sys
sys.setrecursionlimit(10000)
def circle2nd(U1,P1,P2,P3,P4):
    """second intersection of circles (U1,P1,P2) and (U1,P3,P4) other than U1 — numeric params only."""
    def circ3(p1,p2,p3):
        f,g,h=sp.symbols('f g h')
        eqs=[pt[0]**2+pt[1]**2+f*pt[0]+g*pt[1]+h for pt in [p1,p2,p3]]
        sol=sp.solve(eqs,[f,g,h],dict=True)[0]
        return (sol[f],sol[g],sol[h])
    f1,g1,h1=circ3(U1,P1,P2);f2,g2,h2=circ3(U1,P3,P4)
    # subtract: radical line through U1 and e: (f1-f2)x+(g1-g2)y+(h1-h2)=0; U1 on it.
    # e = second intersection: solve with circle1
    x,y=sp.symbols('x y')
    dl=[(f1-f2)*x+(g1-g2)*y+(h1-h2), x**2+y**2+f1*x+g1*y+h1]
    sols=sp.solve(dl,[x,y],dict=True)
    # pick solution != U1
    for s in sols:
        if sp.simplify(s[x]-U1[0])!=0 or sp.simplify(s[y]-U1[1])!=0:
            return sp.Matrix([s[x],s[y]])
    return None
# numeric random check of full chain: substitute random values, compute I and e, test collinearity
random.seed(1)
for trial in range(3):
    vals={A:random.uniform(0.5,2),B:random.uniform(0.5,2),C:random.uniform(0.5,2),D:random.uniform(0.5,2),
          u:random.uniform(0.5,2),v:random.uniform(0.5,2),p:0.6,q:0.8}
    Is=sp.Matrix([sp.N(I[0].subs(vals),15),sp.N(I[1].subs(vals),15)])
    aN=[float(vals[A]),0];bN=[float(vals[B]),0]
    cN=[float(vals[C]*vals[p]),float(vals[C]*vals[q])];dN=[float(vals[D]*vals[p]),float(vals[D]*vals[q])]
    U1N=[float(vals[u]),float(vals[v])]
    e=circle2nd(U1N,aN,bN,cN,dN)
    cross=float(sp.N(Is[0]*e[1]-Is[1]*e[0],12))
    mag=float(sp.N((Is[0]**2+Is[1]**2)*(e[0]**2+e[1]**2),12))**0.5
    print(f'trial {trial}: collinearity cross/mag = {cross/mag:.2e}')
