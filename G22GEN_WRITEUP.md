# G22-GEN — full writeup (near-miss, strongest artifact of the search)

**Status**: verified true, original statement (no exact literature match found), but proof-machinery overlap with USAMO 2006 P6 / ISL 2009 G4 — below benchmark difficulty for anyone who knows that toolkit. Retained as the best available artifact if the difficulty target is lowered.

## Problem
Let \(ABCD\) be a convex cyclic quadrilateral. Let \(P = AB \cap CD\) and \(Q = AD \cap BC\). Points \(E\) on \(AB\) and \(F\) on \(CD\) satisfy
\[\frac{AE}{AB} = \frac{DF}{DC}.\]
Line \(EF\) meets \(AD\) at \(S\) and \(BC\) at \(T\). Prove that the circumcircles of triangles \(PEF\) and \(QST\) are tangent.

## Synthetic solution

**Step 1 — the Miquel point.** Let \(U\) be the Miquel point of the complete quadrilateral formed by lines \(AB, BC, CD, DA\) — — the common point of the circumcircles of the four triangles \(BCP\), \(ABQ\), \(ADP\), \(CDQ\) formed by taking the four lines three at a time.. Standard fact: since \(ABCD\) is cyclic, \(U\) lies on line \(PQ\), and \(U\) is the inverse of \(G = AC \cap BD\) in the circumcircle of \(ABCD\). (Both machine-verified; classical — Brokard/Miquel cluster.)

**Step 2 — the spiral pivot.** \(U\) is the center of the spiral similarity \(\sigma\) carrying segment \(AB\) to segment \(DC\) (standard: the Miquel point of a complete quadrilateral is the pivot sending either pair of opposite sides to each other). Because \(AE/AB = DF/DC\), the ratio-preserving pivot sends \(E \mapsto F\). Hence \(\triangle UAE \sim \triangle UDF\) (spiral similarity triangles), giving \(\angle UEA = \angle UFD\).

**Step 3 — \(U\) on circle \((PEF)\).** Since \(\angle UEP = \angle UEA\) (same line \(AB\)) and \(\angle UFP = \angle UFD\) (same line \(CD\)), we get \(\angle UEP = \angle UFP\), so \(P, E, U, F\) concyclic — \(U\) lies on circle \((PEF)\).

**Step 4 — \(U\) on circle \((QST)\).** Menelaus in \(\triangle\) configurations twice (line \(EF\) cutting the quad sides) plus the ratio condition yield \(AS/SD = BT/TC\) — i.e., \(S\) on \(AD\) and \(T\) on \(BC\) divide their sides in the same ratio. The spiral similarity \(\sigma'\) at \(U\) sending \(AD \to BC\) (the other pivot of the same Miquel point) therefore sends \(S \mapsto T\), and the analogous angle chase gives \(Q, S, T, U\) concyclic.

**Step 5 — tangency at \(U\).** The two pivots give rotation angles \(\angle EUF = \angle AUD\) (from \(\sigma: A{\mapsto}D, B{\mapsto}C, E{\mapsto}F\)) and \(\angle SUT = \angle AUB\) (from \(\sigma': A{\mapsto}B, D{\mapsto}C, S{\mapsto}T\), using \(AS/SD = BT/TC\) from step 4). Since \(E, F, S, T\) are collinear, subtracting the pivot rotation angles yields the directed-angle identity
\[\angle EUS = \angle TUF \pmod{180^\circ}\]
(numerically confirmed machine-floor in all tested instances). Now invert about \(U\): circle \((PEF)\) becomes the line through the images of \(P, E, F\), and circle \((QST)\) becomes the line through the images of \(Q, S, T\); the identity above is exactly the parallelism of these two image lines, which is the inverted form of tangency at \(U\). Hence the circles are tangent at \(U\). ∎

(Numerically confirmed structure: \(\angle AUD = \angle BUC\) and \(UD/UA = UC/UB\) (pivot \(\sigma\) exists); \(\angle AUB = \angle DUC\) (pivot \(\sigma'\) exists); \(U\) on line \(PQ\) machine-floor; \(\angle EUS = \angle TUF\) machine-floor in all instances.)

## Verification
- Machine-floor exact (worst deviation 3.7e-14) across 100 instance-ratio combinations, 4 random seeds, \(t \in [0.17, 0.83]\).
- Fails for non-complementary ratios (\(AE/AB \ne DF/DC\)): deviations 0.02–0.8 — the ratio symmetry is load-bearing.
- Fails in non-cyclic quadrilaterals: deviations 0.006–0.21 — cyclicity is load-bearing.

## Why it is not the answer to the search
The core recognition — *the Miquel point is the whole problem* — is exactly the machinery of USAMO 2006 P6 and ISL 2009 G4, both standard enrichment curriculum (Victor Rong's Miquel handout contains the pivot technique with same-ratio points as a worked example, Serbia MO 2017). A solver fluent in that toolkit solves this in one recognition step plus an angle chase. Killed by the same standard the user applied to DA-1 ("proof is similar to 2018/6").

## What would save it
Nothing within the statement — the overlap is in the proof, not the problem. If the difficulty target is lowered to G3–G5 this is a clean, verified, elegant problem with a genuine twist on known machinery (the midpoint-specific Thales step of the original is unavailable; the general pivot argument is required).
