import numpy as np
from itertools import combinations
from tangential_scan import lineX, build_seeds, circle3

def coll3v(P1,P2,P3):
    v1=P2-P1;v2=P3-P1
    n1=np.linalg.norm(v1);n2=np.linalg.norm(v2)
    if n1<1e-9 or n2<1e-9: return 0.0
    return abs(np.cross(v1,v2))/n1/n2

def scan(nq=10):
    rng=np.random.RandomState(42)
    quadlist=[]
    while len(quadlist)<nq:
        angs=np.sort(rng.rand(4)*2*np.pi)
        gaps=np.diff(np.concatenate([angs,[angs[0]+2*np.pi]]))
        if min(gaps)<0.4 or max(gaps)>3.3: continue
        seeds=build_seeds(angs)
        if seeds is not None: quadlist.append(seeds)
    names=list(quadlist[0].keys())
    seeds0=quadlist[0]
    # CONCYCLIC quads of seeds
    def concyc_dev(P1,P2,P3,P4):
        ctr,r=circle3(P1,P2,P3)
        if ctr is None: return 1.0
        return abs(np.linalg.norm(P4-ctr)-r)/max(r,1e-9)
    cyc=[]
    for q4 in combinations(names,4):
        devs=[concyc_dev(*[quadlist[qi][n] for n in q4]) for qi in range(nq)]
        if max(devs)<1e-8:
            cyc.append((q4,max(devs)))
    print('exact concyclic seed-quads:',len(cyc))
    for c in cyc: print('  ',c)
    # CONCURRENT line triples: lines through disjoint seed pairs
    pairs=list(combinations(names,2))
    # distinct lines only
    def same_line_pts(P1,P2,P3,P4):
        return coll3v(P1,P2,P3)<1e-7 and coll3v(P1,P2,P4)<1e-7
    lines=[]
    for pr in pairs:
        P1,P2=seeds0[pr[0]],seeds0[pr[1]]
        if np.linalg.norm(P2-P1)<1e-8: continue
        found=False
        for rep,members in lines:
            r1,r2=seeds0[rep[0]],seeds0[rep[1]]
            if same_line_pts(r1,r2,P1,P2):
                members.append(pr);found=True;break
        if not found:
            lines.append((pr,[pr]))
    reps=[r for r,_ in lines]
    print('distinct lines:',len(reps))
    # concurrency: triples of distinct lines meet at one point — exact across quads
    # sample: test triples involving at least one Q-line
    conc=[]
    qlines=[r for r in reps if 'Q' in r]
    tested=0
    for ql in qlines:
        for o1,o2 in combinations([r for r in reps if r!=ql],2):
            if len({ql[0],ql[1],o1[0],o1[1],o2[0],o2[1]})<6: continue
            tested+=1
            devs=[]
            ok=True
            for qi in range(nq):
                seeds=quadlist[qi]
                X=lineX(seeds[o1[0]],seeds[o1[1]],seeds[o2[0]],seeds[o2[1]])
                if X is None: ok=False;break
                devs.append(coll3v(seeds[ql[0]],seeds[ql[1]],X))
            if ok and max(devs)<1e-9:
                conc.append((ql,o1,o2,max(devs)))
    print(f'Q-line concurrency hits (tested {tested}):',len(conc))
    for c in conc[:20]:
        print('  line',c[0],'through X(',c[1],'x',c[2],')',f'{c[3]:.0e}')

scan()
