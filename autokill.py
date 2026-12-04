"""Auto-kill filter for scan hits: encodes every triviality class discovered this session.
Usage: from autokill import kill_reason; reason = kill_reason(sig) -> None (survives) or string (kill chain)."""
import re

ONCIRCLE_PAT = re.compile(r'^(arcmid[+-]|sec\(|inter\()')
def on_main_circle(name):
    # objects lying on the main unit circle: vertices, arcmid+-, sec(*) second intersections
    if name in 'ABCD': return True
    if name.startswith('arcmid+') or name.startswith('arcmid-'): return True
    if name.startswith('sec('): return True
    return False

# lines incident to each vertex (for degenerate tgx)
INCIDENT = {'A': {'AB','DA','AC'}, 'B': {'AB','BC','BD'}, 'C': {'BC','CD','AC'}, 'D': {'CD','DA','BD'}}

def is_degenerate_object(name):
    # tgxV.L with V incident to L is just V
    m = re.match(r'^tgx([ABCD])\.([AB][ABCD])$', name)
    if m and m.group(2) in INCIDENT[m.group(1)]: return True
    return False

def kill_reason(sig):
    names = [x for x in sig if x not in ('CC','PERP','PARA')]
    # raw degenerate objects
    for n in names:
        if is_degenerate_object(n):
            return 'degenerate object %s collapses to vertex' % n
    iscc = sig[0] == 'CC' if sig else False
    if iscc:
        objs = names
        if all(on_main_circle(n) for n in objs):
            return 'on-circle artifact: all objects lie on main circle, trivially concyclic'
    # ccen(face) = O in cyclic quads
    def ccenO(n):
        return n.startswith('ccen(')
    # tangent-length perpendicular bisector trivialities:
    # any hit with ccen(face)=O + mid(XY) + tgXY-style tangent intersection of same pair
    joined = ' '.join(names)
    if any(ccenO(n) for n in names):
        # O involved: check for perp-bisector structure mid+tg of same side
        for side in ('AB','BC','CD','DA','AC','BD'):
            if ('mid(%s)' % side) in names and ('tg' + side) in names:
                return 'tangent-intersection equidistant lemma: on perp bisector of %s, universal' % side
        for side in ('AB','BC','CD','DA','AC','BD'):
            if ('arcmid+' + side in names or 'arcmid-' + side in names):
                # O + arcmid = perp bisector line; third point on it?
                for n in names:
                    if n.startswith('tgx') or n.startswith('tg'):
                        return 'tangent point equidistant perp-bisector triviality (Newton/tangent-length)'
    # harmonic diagonal characterization: tgBD on line AC, tgAC on line BD
    if 'tgBD' in names:
        others = [n for n in names if n != 'tgBD']
        ac_objs = [n for n in others if n in ('A','C','mid(AC)','inter(AC,BD)','arcmid+AC','arcmid-AC')]
        if len(others) == len(ac_objs) and others:
            return 'harmonic diagonal triviality: all objects on line AC'
    if 'tgAC' in names:
        others = [n for n in names if n != 'tgAC']
        bd_objs = [n for n in others if n in ('B','D','mid(BD)','inter(AC,BD)','arcmid+BD','arcmid-BD')]
        if len(others) == len(bd_objs) and others:
            return 'harmonic diagonal triviality: all objects on line BD'
    # proj/refl same-line height-ratio triviality (Ptolemy in disguise)
    for side in ('AB','BC','CD','DA','AC','BD'):
        has_proj = any(re.match(r'^proj\([ABCD],' + side + r'\)$', n) for n in names)
        has_refl = any(re.match(r'^refl\([ABCD],' + side + r'\)$', n) for n in names)
        if has_proj and has_refl:
            return 'proj/refl same-line %s: height-ratio triviality, Ptolemy content in disguise' % side
    # Newton concurrency fragments in tangential/bicentric
    conts = [n for n in names if n.startswith('cont')]
    if len(conts) == 2:
        opp = ({'contAB','contCD'}, {'contBC','contDA'})
        if any(set(conts) == o for o in opp) and any(n == 'inter(AC,BD)' or n == 'I' for n in names):
            return 'Newton theorem fragment: contact chords concur at diagonal point, classical'
    return None

if __name__ == '__main__':
    import pickle, sys
    for f in sys.argv[1:]:
        d = pickle.load(open(f, 'rb'))
        out = d.get('out', d)
        for fam in out:
            surv = []
            kills = {}
            for sig in out[fam]:
                r = kill_reason(sig)
                if r: kills[r] = kills.get(r, 0) + 1
                else: surv.append(sig)
            print(fam, 'total', len(out[fam]), 'surviving', len(surv))
            for r, c in sorted(kills.items(), key=lambda x: -x[1]):
                print('  kill[%dx]: %s' % (c, r))
            for s in surv[:30]:
                print('  SURVIVOR:', s)
