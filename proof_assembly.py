import sympy as sp
# Inverted plane: u2=origin, m1=x-axis, m2 direction (p,q) with p^2+q^2=1 substituted at end.
# U1=(u,v). a=(A,0),b=(B,0) on m1; c=C*(p,q), d=D*(p,q) on m2.
A,B,C,D,u,v,p,q=sp.symbols('A B C D u v p q', nonzero=True)
def circle_meet_line2(p1,p2,p3,known_param,unit):
    """circle through pts p1,p2,p3 meets line through origin in direction `unit` at params t1=known_param and t2; return t2.
    points on line: t*unit. circle x^2+y^2+f x+g y+h=0. on line: t^2 + t(f ux + g uy) + h = 0 -> roots product = h."""
    # solve f,g,h from three points
    f,g,h=sp.symbols('f g h')
    eqs=[]
    for pt in [p1,p2,p3]:
        x,y=pt[0],pt[1]
        eqs.append(x**2+y**2+f*x+g*y+h)
    sol=sp.solve(eqs,[f,g,h], dict=True)[0]
    hh=sp.simplify(sol[h])
    ux,uy=unit
    # roots of t^2+t(f ux+g uy)+h: product = h -> t2 = h/known_param
    return sp.simplify(hh/known_param)
U1=sp.Matrix([u,v])
a=sp.Matrix([A,0]);b=sp.Matrix([B,0])
c=sp.Matrix([C*p,C*q]);d=sp.Matrix([D*p,D*q])
m1=(1,0);m2=(p,q)
print('computing x1...',flush=True)
x1=circle_meet_line2(U1,a,d,A,m1)  # a is the known intersection on m1
print('x1 done',flush=True)
x2=circle_meet_line2(U1,a,d,D,m2)
print('x2 done',flush=True)
y1=circle_meet_line2(U1,b,c,B,m1)
print('y1 done',flush=True)
y2=circle_meet_line2(U1,b,c,C,m2)
print('y2 done',flush=True)
sp.printing.print_latex(x1)
out=open('assembly_intermediate.txt','w')
for nm,e in [('x1',x1),('x2',x2),('y1',y1),('y2',y2)]:
    out.write(f'{nm} = {sp.simplify(e)}\n\n')
out.close()
print('INTERMEDIATE SAVED',flush=True)
# points in plane: X1=x1*(1,0) etc
X1p=sp.Matrix([x1,0]);Y1p=sp.Matrix([y1,0])
X2p=sp.Matrix([x2*p,x2*q]);Y2p=sp.Matrix([y2*p,y2*q])
# line X1Y1 ∩ X2Y2: solve X1 + s(Y1-X1) = X2 + t(Y2-X2)
s,t=sp.symbols('s t')
sol=sp.solve(list(X1p+s*(Y1p-X1p)-X2p-t*(Y2p-Y2p)),[s,t],dict=True)
print('intersection solve done',flush=True)
ss=sol[0][s]
I=sp.simplify(X1p+ss*(Y1p-X1p))
out=open('assembly_I.txt','w');out.write(str(I));out.close()
print('I SAVED — collinearity-vs-e assembly next heartbeat',flush=True)
