# Tangential × Miquel scan — 2h review report (for user + supervisor)

## Verified-exact results (50+ random tangential quads, machine floor)

**Catalog: 24 distinct concurrency triples** in the polar world (TANGENTIAL_CATALOG.md), including:
- T1: AC, BM, DL concurrent (and mirror AC, BN, DK) — vertex-to-opposite-touchpoint lines meet the diagonal
- T1': BD, AL, CK and BD, AM, CN concurrent
- Merged: AC, EF, KL, MN ALL pass through one point; BD, EF, KN, LM through another
- All exact-proven by rational specialization (T1: 3 exact rational configs, dev exactly 0)

## Structural decode (the honest part)

1. The merged point X = AC∩EF∩KL∩MN is **the pole of BD** wrt the incircle — and this decomposition is nearly automatic: polars of B,D are KL,MN so KL∩MN is the pole of BD by La Hire, trivially. The only non-trivial content: (i) KL∩MN lies on AC, (ii) it lies on EF.
2. Both are plausibly classical 19th-century tangential-quad facts (Brianchon/polar reciprocation of cyclic-quad diagonal theorems; the seed fact KM∩LN∩AC∩BD at P is already Newton-classical). Everything lives on the two diagonals; depth-2 self-incidence scan found only definitional trivialities.
3. T1 resists polar reduction (no seed on polar of X1) but still lives on diagonal AC — kill-risk high, verdict pending lit check.

## Q-coupling: comprehensively empty (the designed premise confirmed negatively)

At depth 1–2, ZERO exact incidences coupling the Miquel point Q with the polar world:
- Q collinear with any seed/depth-1 pair: 0
- Q concyclic with seed triples beyond definitional Miquel circles: 0
- Circles through Q tangent to incircle: 0; tangent to sides/diagonals: 0
- Lines Q–touchpoint through P/E/F/I: 0; depth-2 Q-line intersections on polar lines: 0
- General-quad corner-incenters lane (I1..I4): zero exact couplings at depth 0-1

**Interpretation**: exact unconditional incidences coupling Q with the polar world essentially do not exist at scannable depth — consistent with the design premise that the coupling is genuinely nonlinear, but it means forward scanning can't find such problems because there is nothing exact to find. The viable direction for this seed is CONDITIONAL content (e.g. constraints under which a Q×polar incidence holds) or backward invention.

## Recommendation

- Treat T1/T2 family as mid-level classical-polar content at best (lit check pending; likely known since Newton/Brianchon era).
- Pivot Q-coupling to conditional/metric shapes: scan for configurations where a Q-involving incidence holds IFF a metric condition on the tangential quad holds (e.g. bicentric specialization — quad both tangential and cyclic). Bicentric quads are the natural intersection of the two worlds and a classic ISL playground.
