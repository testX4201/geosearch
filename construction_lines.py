"""Construction-forced incidence analysis: for each object name, the set of canonical lines it lies on BY CONSTRUCTION.
Lines named as tuples ('line',X,Y) with X,Y in vertices or face-centers; also ('sideline','AB') etc.
Then: a coll hit (P,Q,R) is trivial if R lies on a construction line determined by P,Q or the line PQ itself is construction-forced."""
import re

def face_opp(v):
    return {'A':'BCD','B':'ACD','C':'ABD','D':'ABC'}[v]

def lines_of(name):
    """Return list of frozenset-pair descriptors: each is a frozenset of two endpoint-tokens the object is collinear with by construction."""
    out=[]
    # direct side/diagonal objects
    m=re.match(r'^cont(AB|BC|CD|DA)$',name)
    if m:
        s=m.group(1)
        out.append(frozenset((s[0],s[1])))  # on the side line itself
        return out
    m=re.match(r'^inter\((..),(..)\)$',name)
    if m:
        out.append(frozenset(m.group(1)))
        out.append(frozenset(m.group(2)))
        return out
    m=re.match(r'^mid\((.)(.)\)$',name)
    if m:
        out.append(frozenset((m.group(1),m.group(2))))
        return out
    m=re.match(r'^proj\((.),(..)\)$',name) or re.match(r'^refl\((.),(..)\)$',name)
    if m:
        out.append(frozenset(m.group(2)))
        return out
    m=re.match(r'^r([ioc])\((.)(.)\)$',name)
    if m:
        ty={'i':'incen','o':'ortho','c':'centr'}[m.group(1)]
        v1,v2=m.group(2),m.group(3)
        out.append(frozenset((v1,ty+'('+face_opp(v1)+')')))
        out.append(frozenset((v2,ty+'('+face_opp(v2)+')')))
        return out
    m=re.match(r'^sec\((.),(incen|ortho|centr)\)$',name)
    if m:
        v=m.group(1)
        out.append(frozenset((v,m.group(2)+'('+face_opp(v)+')')))
        return out
    return out

def construction_forced_coll(triple):
    """triple: tuple of 3 names. Kill if one lies on a construction line through the other two,
    or two share a construction line containing the third's construction line, etc. Conservative version:
    check if any object has a construction line whose both endpoints are among the other two objects,
    or if two objects are both construction-incident to the same line AND the third is too."""
    a,b,c=triple
    # case 1: object c construction-incident on line through objects a,b — endpoints are object NAMES
    for x,y,z in [(a,b,c),(a,c,b),(b,c,a)]:
        for ln in lines_of(z):
            eps=list(ln)
            if len(eps)==2 and eps[0] in (x,y) and eps[1] in (x,y):
                return '%s construction-forced on line(%s,%s)'%(z,x,y)
    # case 2: all three share a common construction line (e.g. A, incen(BCD), ri(AB) all on line(A,incen(BCD)))
    la=set()
    for n in triple:
        ls=lines_of(n)
        la=la|set(ls) if la else set(ls)
    # intersection of line-sets
    sets=[set(lines_of(n)) for n in triple]
    if all(sets):
        common=sets[0]
        for s in sets[1:]:common=common&s
        if common:
            return 'all three construction-forced on same line %s'%str(list(common)[0])
    # case 3: x is endpoint-token inside y's construction line: e.g. coll(A, incen(BCD), ri(AB)):
    # ri(AB) has line (A,incen(BCD)) — both A and incen(BCD) are the other two objects!
    for x,y,z in [(a,b,c),(a,c,b),(b,c,a)]:
        for ln in lines_of(z):
            eps=sorted(ln)
            if len(eps)==2 and eps[0]==x and eps[1]==y:
                return '%s on construction line of %s-%s'%(z,x,y)
            if len(eps)==2 and eps[0]==y and eps[1]==x:
                return '%s on construction line of %s-%s'%(z,x,y)
    return None


def vertex_shared_line_kill(triple):
    """Kill if two objects are construction-incident to lines through the third (a vertex),
    both lines being the SAME line — e.g. (A, ri(AB), sec(A,incen)) all on line(A,incen(BCD))."""
    a,b,c=triple
    for vtx,x,y in [(a,b,c),(b,a,c),(c,a,b)]:
        if vtx not in 'ABCD' or len(vtx)!=1:continue
        lx=lines_of(x);ly=lines_of(y)
        for l1 in lx:
            for l2 in ly:
                if l1==l2 and vtx in l1:
                    return 'all on construction line through %s'%vtx
    return None

CENTER_ALIAS={'ro':'anticenter','rc':'quad-centroid'}
def center_collapse(name):
    if re.match(r'^ro\(..\)$',name) or re.match(r'^ro\(..\)$',name):return 'anticenter'
    return None

def shared_line_anyobject_kill(triple):
    """Kill if two objects share a construction line whose endpoint is the third object (any type).
    Also: vertex trivially on any line through it; endpoints can match the third object directly."""
    a,b,c=triple
    for third,x,y in [(a,b,c),(b,a,c),(c,a,b)]:
        for l1 in lines_of(x):
            for l2 in lines_of(y):
                if l1==l2 and third in l1:
                    return '%s and %s share construction line through %s'%(x,y,third)
    return None

NEWTON_STEINER_KNOWN=True
def classical_kill(sig):
    names=[x for x in sig if x not in ('CC','PERP','PARA')]
    ss=set(names)
    # Newton line: incenter with diagonal midpoints in tangential quads
    if 'I' in ss and 'mid(AC)' in ss and 'mid(BD)' in ss:
        return 'Newton line of tangential quad, classical'
    # angle-bisector sharing: vertex, I, incen of face containing vertex's adjacent vertices
    for v in 'ABCD':
        for f in ('incen',):
            for face in ('ABC','ABD','ACD','BCD'):
                if v in face and v in ss and 'I' in ss and f+'('+face+')' in ss:
                    return 'incenter objects share angle bisector at %s — trivial'%v
    # Steiner: reflections of a circle point over two sides + orthocenter
    for n in names:
        m=re.match(r'^refl\((.),(..)\)$',n)
        if m:
            v=m.group(1)
            others=[x for x in names if x!=n]
            refls=[x for x in others if re.match(r'^refl\('+v+r',..\)$',x)]
            orthos=[x for x in others if x.startswith('ortho(')]
            if refls and orthos:
                return 'Steiner line theorem: reflections of circle point over sides collinear with orthocenter, classical'
    return None
