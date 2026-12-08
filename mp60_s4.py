import mpmath as mp
mp.mp.dps=60
from mp60_verify import build_bicen_mp, build_pool_mp, lineX, circle3, norm, dotp

def solve_tan_mp(C1,r1,C2,r2,C3,r3,x0,iters=300):
    x=mp.matrix([x0[0],x0[1],x0[2]])
    def resid(x):
        out=[]
        for (C,ri) in [(C1,r1),(C2,r2),(C3,r3)]:
            d=norm(x[:2]-C)
            out.append(d-(x[2]+ri))
        return mp.matrix(out)
    for it in range(iters):
        r=resid(x)
        if max(abs(r[0]),abs(r[1]),abs(r[2]))<mp.mpf('1e-50'): break
        eps=mp.mpf('1e-30')
        J=mp.zeros(3,3)
        for j in range(3):
            e=mp.matrix([0,0,0]);e[j]=eps
            rj=(resid(x+e)-r)/eps
            for i in range(3): J[i,j]=rj[i]
        try: step=mp.lu_solve(J,r)
        except Exception: return None
        nrm=norm(step)
        if nrm>mp.mpf('0.5'): step=step*mp.mpf('0.5')/nrm
        x=x-step
    r=resid(x)
    if max(abs(r[0]),abs(r[1]),abs(r[2]))>mp.mpf('1e-30'): return None
    if x[2]<mp.mpf('1e-10'): return None
    return x

def coll3_mp(A,B,C):
    v1=B-A;v2=C-A
    n1=norm(v1)
    return abs(v1[0]*v2[1]-v1[1]*v2[0])/n1

tests=[(mp.mpf('0.3'),mp.mpf('1.5'),mp.mpf('3.1')),(mp.mpf('0.9'),mp.mpf('2.2'),mp.mpf('4.0'))]
for ang in tests:
    A,B,C,D=build_bicen_mp(*ang)
    p=build_pool_mp(A,B,C,D)
    P,I,E=p['P'],p['I'],p['E']
    # incircle radius: dist from I to line AB
    v=B-A
    rI=abs(v[0]*(I-A)[1]-v[1]*(I-A)[0])/norm(v)
    c1,r1c=circle3(P,A,B)
    c2,r2c=circle3(P,C,D)
    sols=[]
    z=mp.matrix([0,0])
    for x0 in [(mp.mpf('0.4'),mp.mpf('0.4'),mp.mpf('0.6')),(mp.mpf('-0.4'),mp.mpf('0.3'),mp.mpf('0.5')),
               (mp.mpf('0'),mp.mpf('-0.4'),mp.mpf('0.8')),(mp.mpf('0.5'),mp.mpf('-0.3'),mp.mpf('1.5')),
               (mp.mpf('-0.5'),mp.mpf('-0.5'),mp.mpf('2.0')),(mp.mpf('0.2'),mp.mpf('0.5'),mp.mpf('1.0'))]:
        sol=solve_tan_mp(c1,r1c,c2,r2c,I,rI,mp.matrix(x0))
        if sol is not None and not any(norm(sol[:2]-t[:2])<mp.mpf('1e-20') for t in sols):
            sols.append(sol)
    print('sols found:',len(sols))
    if len(sols)<2: continue
    s1,s2=sols[0],sols[1]
    def u3(s):
        d=norm(s[:2]-I)
        return I+rI*(s[:2]-I)/d
    u1,u2=u3(s1),u3(s2)
    print('  chord-through-P residual: %.2e'%mp.mpf(coll3_mp(u1,u2,P)))
    print('  chord-through-E residual: %.2e'%mp.mpf(coll3_mp(u1,u2,E)))
