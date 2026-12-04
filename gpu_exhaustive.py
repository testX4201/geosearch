"""Exhaustive all-triples + all-quads scan, bicentric/harmonic/control, incircle-enriched objects. Hour-scale job."""
import torch, math, os as _os, time, pickle, itertools
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
_cd = _os.path.dirname(_os.path.abspath(__file__))
_s = open(_os.path.join(_cd, 'gpu_harm3.py')).read()
GUARD = chr(10) + 'if ' + chr(95) + chr(95) + 'name' + chr(95) + chr(95)
exec(_s.split(GUARD)[0])
src2 = open(_os.path.join(_cd, 'gpu_bicentric.py')).read()
g0 = src2.find('def gen_bicentric'); g1 = src2.find('def main')
exec(src2[g0:g1])
src3 = open(_os.path.join(_cd, 'gpu_bicentric2.py')).read()





def incenter_quad(P):
    A,Bm,C,D=P[:,0],P[:,1],P[:,2],P[:,3]
    def u(v):return v/v.norm(dim=-1,keepdim=True).clamp_min(1e-9)
    dA=u(Bm-A)+u(D-A)
    dB=u(A-Bm)+u(C-Bm)
    l1=line_pp(A,A+dA)
    l2=line_pp(Bm,Bm+dB)
    return inter_ll(l1,l2)


def build_bicentric_objects(P,L):
    P2,names,anc=build_depth2(P,L)
    objs=[P2[:,i] for i in range(P2.shape[1])]
    names=list(names);anc=list(anc)
    def add(t,nm,an):objs.append(t);names.append(nm);anc.append(an)
    I=incenter_quad(P)
    add(I,'I',15)
    ln=['AB','BC','CD','DA','AC','BD']
    for li in range(4):
        pr=proj(I,L[:,li])
        add(pr,'cont'+ln[li],15)
    P3=torch.stack(objs,dim=1)
    return P3,names,anc


def scan_exhaustive(P2, names, anc, B, thresh=4e-5, minshare=0.92, tag='', quads=True):
    N = len(names)
    res = []
    fin = torch.isfinite(P2).all(-1)
    big = (P2 * P2).sum(-1).sqrt() < 40
    ok0 = fin & big
    anc_t = torch.tensor(anc, device=dev)
    T0 = time.time()
    tcount = 0

    def flush_tri(chunk):
        if not chunk: return
        ti = torch.tensor(chunk, device=dev)
        aa = P2[:, ti[:, 0]]; bb = P2[:, ti[:, 1]]; cc = P2[:, ti[:, 2]]
        area = (bb[..., 0] - aa[..., 0]) * (cc[..., 1] - aa[..., 1]) - (bb[..., 1] - aa[..., 1]) * (cc[..., 0] - aa[..., 0])
        scale = (((bb - aa) ** 2).sum(-1).sqrt() * ((cc - aa) ** 2).sum(-1).sqrt()).clamp_min(1e-9)
        v = (area.abs() / scale < thresh)
        ok = ok0[:, ti[:, 0]] & ok0[:, ti[:, 1]] & ok0[:, ti[:, 2]]
        d1 = ((aa - bb) ** 2).sum(-1) > 1e-6; d2 = ((aa - cc) ** 2).sum(-1) > 1e-6; d3 = ((bb - cc) ** 2).sum(-1) > 1e-6
        sh = (v & ok & d1 & d2 & d3).float().mean(0)
        for h in torch.nonzero(sh >= minshare).flatten().tolist():
            i, j, k = [int(x) for x in ti[h]]
            u = int(anc_t[i] | anc_t[j] | anc_t[k])
            if (u & 15) != 15: continue
            res.append((tuple(sorted((names[i], names[j], names[k]))), float(sh[h])))

    chunk = []
    for t in itertools.combinations(range(N), 3):
        chunk.append(t); tcount += 1
        if len(chunk) >= 2048:
            flush_tri(chunk); chunk = []
    flush_tri(chunk)
    print(tag, 'triples done', tcount, 'hits so far', len(res), 'time', time.time() - T0, flush=True)
    if quads:
        qcount = 0

        def flush_quad(chunk):
            if not chunk: return
            ti = torch.tensor(chunk, device=dev)
            aa = P2[:, ti[:, 0]]; bb = P2[:, ti[:, 1]]; cc = P2[:, ti[:, 2]]; dd = P2[:, ti[:, 3]]
            cen, rad = circ3(aa, bb, cc)
            dist_ = (((dd - cen) ** 2).sum(-1).sqrt() - rad).abs()
            ok = ok0[:, ti[:, 0]] & ok0[:, ti[:, 1]] & ok0[:, ti[:, 2]] & ok0[:, ti[:, 3]] & torch.isfinite(rad) & (rad < 60)
            ds = [((x - y) ** 2).sum(-1) > 1e-6 for x, y in [(aa, bb), (aa, cc), (aa, dd), (bb, cc), (bb, dd), (cc, dd)]]
            okk = ok & ds[0] & ds[1] & ds[2] & ds[3] & ds[4] & ds[5]
            sh = ((dist_ < thresh) & okk).float().mean(0)
            for h in torch.nonzero(sh >= minshare).flatten().tolist():
                qq = [int(x) for x in ti[h]]
                u = 0
                for x in qq: u |= int(anc_t[x])
                if (u & 15) != 15: continue
                res.append((('CC',) + tuple(sorted(tuple(names[x] for x in qq))), float(sh[h])))

        chunk = []
        for t in itertools.combinations(range(N), 4):
            chunk.append(t); qcount += 1
            if len(chunk) >= 512:
                flush_quad(chunk); chunk = []
            if qcount % 200000 == 0:
                print(tag, 'quads progress', qcount, 'time', time.time() - T0, flush=True)
        flush_quad(chunk)
        print(tag, 'quads done', qcount, 'time', time.time() - T0, flush=True)
    return res


def main():
    T0 = time.time()
    B = 8192
    vidx = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]
    fams = {}
    PB, _ = gen_bicentric(B, seed=0)
    fams['bicentric'] = PB
    fams['harmonic'] = gen_harmonic(B, seed=0)
    torch.manual_seed(1)
    ang = torch.sort(torch.rand(B, 4, device=dev) * 6.283185307, dim=1).values
    fams['gen'] = torch.stack([torch.cos(ang), torch.sin(ang)], dim=-1)
    out = {}
    for tag, P in fams.items():
        L = torch.stack([line_pp(P[:, i], P[:, j]) for i, j in vidx], dim=1)
        P3, names, anc = build_bicentric_objects(P, L)
        res = scan_exhaustive(P3, names, anc, B, tag=tag)
        out[tag] = {}
        for sig, sh in res:
            out[tag][sig] = max(out[tag].get(sig, 0), sh)
        pickle.dump(out, open('/tmp/exhaustive_partial.pkl', 'wb'))
        print(tag, 'objects', len(names), 'hits', len(out[tag]), 'time', time.time() - T0, flush=True)
    pickle.dump(out, open('/tmp/exhaustive_final.pkl', 'wb'))
    for fam in ('bicentric', 'harmonic'):
        hs = out[fam]; gs = out['gen']
        only = [(k, v) for k, v in hs.items() if k not in gs]
        print(fam + '-only:', len(only))
        for k, v in sorted(only, key=lambda x: -x[1])[:60]:
            print('%.2f %s' % (v, k))


main()
