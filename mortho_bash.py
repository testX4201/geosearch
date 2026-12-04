# Bash test M-ORTHO: eliminate and check if angle-sum conclusion reduces trivially
# Method: random numeric instantiation at high precision + algebraic degree probing.
# If the theorem is a low-degree algebraic consequence, numeric interpolation exposes it fast.
# Stronger: use sympy to express constraints and conclusion via resultant on one variable.
import sympy as sp
import sys
a,b,c,d=sp.symbols('a b c d',positive=True)
x,y=sp.symbols('x y',real=True)
XA2=(x-a)**2+y**2;XB2=x**2+(y-b)**2;XC2=(x+c)**2+y**2;XD2=x**2+(y+d)**2
AB2=a**2+b**2;CD2=c**2+d**2
g1=sp.expand(XA2*CD2-XC2*AB2)
g2=sp.expand(XB2*CD2-XD2*AB2)
# linear combination L = g1 - g2 (kills quadratic part)
L=sp.expand(g1-g2)
print('linear part coeffs: x:',sp.factor(L.coeff(x)),'y:',sp.factor(L.coeff(y)),'const:',sp.factor(L.subs({x:0,y:0})),flush=True)
# solve L for y in terms of x
ysol=sp.solve(L,y)
print('y-linear-solution exists:',len(ysol)==1,flush=True)
if ysol:
    ye=ysol[0]
    print('y =',sp.factor(ye),flush=True)
    # substitute into g1 -> quadratic in x
    g1s=sp.expand(g1.subs(y,ye))
    print('g1-after-subst degree in x:',sp.Poly(g1s,x).degree(),flush=True)
    print('leading coeff:',sp.factor(g1s.coeff(x,2)),flush=True)
# conclusion: angle AXB + CXD = pi — algebraic form via tan of sum or cosine equality:
# cosA = ((A-X).(B-X))/(XA XB); cosC = ((C-X).(D-X))/(XC XD); sum=pi => cosA = -cosC
# => ((A-X).(B-X)) * XC*XD + ((C-X).(D-X)) * XA*XB = 0
# squared twice to remove radicals gives degree-8-ish polynomial F.
# Check whether F lies in ideal <g1,g2> — computationally heavy; instead test on 5 random numeric tuples:
import random
random.seed(1)
print('NUMERIC SPOT-CHECK of closed-form X:',flush=True)
for t in range(3):
    va,vb,vc,vd=[random.uniform(0.4,1.8) for _ in range(4)]
    subsd={a:va,b:vb,c:vc,d:vd}
    Le=sp.expand(L.subs(subsd))
    g1e=sp.expand(g1.subs(subsd))
    # solve system numerically via groebner-free: resultant in x then y
    rx=sp.resultant(g1e,g2e,y)
    xs=[r for r in sp.nroots(rx) if abs(sp.im(r))<1e-9]
    print('real x-roots count:',len(xs),flush=True)
print('bash script done',flush=True)
