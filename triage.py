"""Bulk triage: auto-classify miner hits into kill categories; flag unclassified survivors."""
import re, sys, numpy as np
from itertools import combinations

def parse_logs(files):
    fams={}
    for fn in files:
        cur=None
        for line in open(fn):
            m=re.match(r'(v3w\d+-f\d+-n\d) CONDS (\[.*?\]) (VHITS|OHITS)',line)
            if m:
                cur=m.group(1)
                try: conds=eval(m.group(2))
                except: conds=[]
                fams[cur]={'conds':conds,'vhits':[],'ohits':[]}
                continue
            m2=re.match(r'\s+VHIT (v3w\S+) (.*)',line)
            if m2 and m2.group(1) in fams:
                try: fams[m2.group(1)]['vhits'].append(eval(m2.group(2)))
                except: pass
            m3=re.match(r'\s+OHIT (v3w\S+) (.*)',line)
            if m3 and m3.group(1) in fams:
                try: fams[m3.group(1)]['ohits'].append(eval(m3.group(2)))
                except: pass
    return fams

def segs_of(hit):
    return []

def condset(conds):
    return set((c[0],)+tuple(sorted([c[1],c[2]])) for c in conds)

def decoy_analysis(conds,vhit):
    """check if hit is implied by a SUBSET of conds via simple transitivity chains (crude).
    Returns kill reason or None."""
    if vhit[0]=='veq':
        s1,s2=vhit[1],vhit[2]
        # transitive eq: exists chain of input eq conds linking s1 to s2
        adj={}
        for c in conds:
            if c[0]=='eq':
                a,b=c[1],c[2]
                adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
        # bfs
        seen={s1};stack=[s1]
        while stack:
            x=stack.pop()
            for y in adj.get(x,()):
                if y not in seen: seen.add(y);stack.append(y)
        if s2 in seen: return 'eq-transitive-chain'
    if vhit[0]=='vpara':
        s1,s2=vhit[1],vhit[2]
        adj={}
        for c in conds:
            if c[0]=='para':
                a,b=c[1],c[2]
                adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
        seen={s1};stack=[s1]
        while stack:
            x=stack.pop()
            for y in adj.get(x,()):
                if y not in seen: seen.add(y);stack.append(y)
        if s2 in seen: return 'para-transitive-chain'
        # perp-perp: s1 perp X and s2 perp X hmm — check
        for c1 in conds:
            if c1[0]!='perp': continue
            for c2 in conds:
                if c2[0]!='perp' or c2==c1: continue
                if tuple(sorted([c1[1],c1[2]]))==tuple(sorted([s1,c1[1] if c1[1]!=s1 else c1[2]])):
                    pass
        # simpler: s1 perp Z and s2 perp Z for same Z
        perprels=set()
        for c in conds:
            if c[0]=='perp': perprels.add((tuple(sorted([c[1],c[2]]))))
        for z in set(x for p in perprels for x in p):
            if tuple(sorted([s1,z])) in perprels and tuple(sorted([s2,z])) in perprels:
                return 'perp-perp-para-triviality'
    if vhit[0]=='vperp':
        s1,s2=vhit[1],vhit[2]
        # para-perp substitution: s1 parallel Z, Z perp s2
        pararels=set()
        perprels=set()
        for c in conds:
            if c[0]=='para': pararels.add(tuple(sorted([c[1],c[2]])))
            if c[0]=='perp': perprels.add(tuple(sorted([c[1],c[2]])))
        for z in set(x for p in pararels|perprels for x in p):
            if tuple(sorted([s1,z])) in pararels and tuple(sorted([s2,z])) in perprels: return 'para-perp-substitution'
            if tuple(sorted([s2,z])) in pararels and tuple(sorted([s1,z])) in perprels: return 'para-perp-substitution'
    return None

if __name__=='__main__':
    fams=parse_logs(sys.argv[1:])
    survivors=[]
    for tag,d in sorted(fams.items()):
        for vh in d['vhits']:
            kill=decoy_analysis(d['conds'],vh)
            status=kill or 'UNCLASSIFIED'
            print(tag,'vhit',vh,'->',status)
            if not kill: survivors.append((tag,vh,d['conds']))
    print('UNCLASSIFIED SURVIVORS:',len(survivors))
    for s in survivors: print(' ',s)
