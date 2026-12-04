"""Bicentric scan: cyclic+tangential quads, tangent-enriched objects, control-diff vs generic cyclic."""
import torch, math, os as _os
dev = 'cuda' if torch.cuda.is_available() else 'cpu'
_cd = _os.path.dirname(_os.path.abspath(__file__))
_s = open(_os.path.join(_cd, 'gpu_harm3.py')).read()
GUARD = chr(10) + 'if ' + chr(95) + chr(95) + 'name' + chr(95) + chr(95)
exec(_s.split(GUARD)[0])


def gen_bicentric(B, seed=0):
    g = torch.Generator().manual_seed(seed)
    al = (torch.rand(B, generator=g) * 0.9 + 0.4) * 1.1
    be = (torch.rand(B, generator=g) * 0.9 + 0.4) * 1.1
    S = 2 * math.pi - al - be
    tgt = torch.sin(be / 2) - torch.sin(al / 2)
    lo = torch.full_like(al, 0.05)
    hi = S - 0.10
    for _ in range(80):
        mid = (lo + hi) / 2
        val = torch.sin(mid / 2) - torch.sin((S - mid) / 2)
        toolow = val < tgt
        lo = torch.where(toolow, mid, lo)
        hi = torch.where(toolow, hi, mid)
    ga = (lo + hi) / 2
    tA = torch.zeros(B); tB = tA + al; tC = tB + be; tD = tC + ga
    ang = torch.stack([tA, tB, tC, tD], 1)
    P = torch.stack([torch.cos(ang), torch.sin(ang)], -1).to(dev)
    def chord(p, q): return ((p - q) ** 2).sum(-1).sqrt()
    res = (chord(P[:, 0], P[:, 1]) + chord(P[:, 2], P[:, 3]) - chord(P[:, 1], P[:, 2]) - chord(P[:, 3], P[:, 0])).abs().max()
    return P, res


def main():
    import time, pickle
    T0 = time.time()
    B = 8192
    PB, res = gen_bicentric(B, seed=0)
    print('constraint residual %.2e' % res.item(), flush=True)
    torch.manual_seed(1)
    ang = torch.sort(torch.rand(B, 4, device=dev) * 6.283185307, dim=1).values
    PG = torch.stack([torch.cos(ang), torch.sin(ang)], dim=-1)
    vidx = [(0, 1), (1, 2), (2, 3), (3, 0), (0, 2), (1, 3)]
    out = {}
    for tag, P in [('bicentric', PB), ('gen', PG)]:
        L = torch.stack([line_pp(P[:, i], P[:, j]) for i, j in vidx], dim=1)
        P3, names, anc = build_harmonic_objects(P, L)
        res2 = scan_objects(P3, names, anc, B)
        out[tag] = {}
        for sig, sh in res2:
            out[tag][sig] = max(out[tag].get(sig, 0), sh)
        print(tag, 'objects', len(names), 'hits', len(out[tag]), 'time', time.time() - T0, flush=True)
    hs = out['bicentric']; gs = out['gen']
    only = [(k, v) for k, v in hs.items() if k not in gs]
    print('bicentric-only:', len(only))
    pickle.dump({'only': only, 'hs': hs, 'gs': gs}, open('/tmp/bicentric1.pkl', 'wb'))
    for k, v in sorted(only, key=lambda x: -x[1])[:40]:
        print('%.2f %s' % (v, k))


main()
