"""Mixed-triple Apollonius scan: circles externally tangent to pairs of non-classical circle
combinations + sigma. Implements the Gergonne/homothety-axis filter: reject triples whose
external homothety axis is a classical line."""
import numpy as np
from bicen_mega import build_bicen, circle3, lineX
from apol_scan import solve_tangent_circle
from funnel_coll import coll3
from itertools import combinations
import sys

def simil(c1,r1,c2,r2,external=True):
    """exsimilicenter (external=True) or insimilicenter of two circles."""
    if external:
        if abs(r1-r2)<1e-12: return None
        return (r2*c1-r1*c2)/(r2-r1)
    return (r2*c1+r1*c2)/(r1+r2)

def hom_axis( triple ):
    """external homothety axis: line through the three pairwise exsimilicenters (they are collinear - Monge)."""
    (c1,r1),(c2,r2),(c3,r3)=triple
    x12=simil(c1,r1,c2,r2,True)
    x13=simil(c1,r1,c3,r3,True)
    if x12 is None or x13 is None: return None
    return x12,x13

def dist_pt_line(P,X,Y):
    return coll3(P,X,Y)

def main():
    rng=np.random.RandomState(int(sys.argv[1]) if len(sys.argv)>1 else 5)
    rows=[]
    tries=0
    while len(rows)<10 and tries<300:
        tries+=1
        V=build_bicen(rng)
        if not V: continue
        circs=V['_circs']
        # candidate circle menu: vertex circumcircles of P/E/F triangles + sigma + Omega
        menu={}
        for k in ('cPAB','cPBC','cPCD','cPDA','cEAD','cEBC','cFAB','cFCD'):
            if k in circs: menu[k]=circs[k]
        menu['SIG']=(V['I'],V['rI'])
        menu['OMG']=(np.array([0.0,0.0]),1.0)
        rows.append((V,menu))
    print('rows:',len(rows),flush=True)
    # pick triples: must include SIG; other two from mixed families (one P-circle, one E/F-circle) or OMG excluded (E-inversion)
    fam_P={'cPAB','cPBC','cPCD','cPDA'}
    fam_EF={'cEAD','cEBC','cFAB','cFCD'}
    results=[]
    for V,menu in rows[:1]:
        pass
    # scan one quad to find which triples have solutions + non-classical axis; then test incidence across quads
    triple_names=[]
    for kp in sorted(fam_P):
        for ke in sorted(fam_EF):
            triple_names.append((kp,ke,'SIG'))
    print('triples to test:',len(triple_names),flush=True)
    out_rows=[]
    for V,menu in rows:
        P,E,F,I,K,L,Mc,N=V['P'],V['E'],V['F'],V['I'],V.get('K'),V.get('L'),V.get('Mc'),V.get('N')
        classical_lines=[('KM',K,Mc),('LN',L,N),('AC',V['A'],V['C']),('BD',V['B'],V['D']),('EF',E,F)]
        rec={}
        for tn in triple_names:
            trip=[menu[tn[0]],menu[tn[1]],menu['SIG']]
            ax=hom_axis(trip)
            if ax is None: continue
            # filter: axis must NOT be a classical line
            isclass=False
            for nm,X,Y in classical_lines:
                if X is None or Y is None: continue
                if coll3(ax[0],X,Y)<1e-6 and coll3(ax[1],X,Y)<1e-6:
                    isclass=True;break
            if isclass: continue
            # solve externally tangent pair
            (c1,r1),(c2,r2),(c3,r3)=trip
            sols=[]
            for x0 in [np.array([a,b,r]) for a in (-0.6,0.0,0.6) for b in (-0.6,0.0,0.6) for r in (0.3,0.8,1.5)]:
                sol=solve_tangent_circle(c1,r1,c2,r2,c3,r3,(1,1,1),x0=x0)
                if sol is not None and not any(np.linalg.norm(sol[:2]-t[:2])<1e-6 and abs(sol[2]-t[2])<1e-6 for t in sols):
                    sols.append(sol)
            if len(sols)>=2:
                rec[tn]=sols[:2]
        out_rows.append((V,rec))
    for V,rec in out_rows:
        print('quad: triples with 2+ sols & non-classical axis:',list(rec.keys()),flush=True)
    # incidence test: for triples present in ALL rows, test chord-through-notable-points
    common=None
    for V,rec in out_rows:
        ks=set(rec.keys())
        common=ks if common is None else common&ks
    print('common triples:',common,flush=True)
    if not common: return
    for tn in sorted(common):
        tests={'P':[], 'E':[], 'F':[], 'I':[], 'O':[]}
        for V,rec in out_rows:
            s1,s2=rec[tn]
            I=V['I'];rI=V['rI']
            def tp(sol):
                x=sol[:2];d=np.linalg.norm(x-I)
                return I+rI*(x-I)/d
            u1,u2=tp(s1),tp(s2)
            for nm in tests:
                tests[nm].append(coll3(u1,u2,V[nm] if nm!='O' else np.array([0.0,0.0])))
        for nm,rs in tests.items():
            print(tn,'chord-through-'+nm,'max %.1e'%max(rs),flush=True)

if __name__=='__main__':
    main()
