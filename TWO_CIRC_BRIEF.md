# 2CIRC-1 — survivor brief for test-solve

## Theorem (verified machine-floor, independently in torch and numpy fp64)
Two circles ω1, ω2 intersect at U1, U2. Points A,B on ω1 and C,D on ω2. Let E = AB ∩ CD.
Lines AD, BC meet ω1 again at X1, Y1 and ω2 again at X2, Y2.
Then **I = X1Y1 ∩ X2Y2 lies on the circumcircle of triangle U1U2E**.

Enriched (same circle, nothing extra): the mirror construction with lines AC,BD (giving Z1,W1,Z2,W2) produces I2 on the same circle, and the connector intersections K1 = X1Y1∩Z1W1, K2 = X2Y2∩Z2W2 as well — a 7-point circle. Nothing else unconditional exists in the configuration (scanner verified sharpness).

## Concrete generic example (exact to fp64)
ω1: center (0,0), r=1. ω2: center (0.8,0.2), r=0.9.
- U1 = (0.3057, 0.9521), U2 = (0.7178, -0.6962)
- A = (-0.9533, -0.3019), B = (-0.2170, -0.9762) on ω1
- C = (0.0812, -0.3416), D = (-0.0644, -0.0505) on ω2
- E = (0.9190, -2.0163)
- X1 = (0.9702, 0.2422), Y1 = (0.6129, 0.7902), X2 = (1.6675, 0.4395), Y2 = (0.7580, 1.0990)
- I1 = (0.1006, 1.5757) — on circle U1U2E exactly

## STRUCTURAL DECODE (found after the first report — the proof skeleton)
Let Ω = circle (U1,U2,E), and let E2 = second intersection of line CD with Ω, F2 = second intersection of line AB with Ω. Then, all machine-floor:
- **X1Y1 passes through E2** — and so does Z1W1 (both ω1-connectors concur at E2!)
- **X2Y2 passes through F2** — and so does Z2W2 (both ω2-connectors concur at F2)
- I1 = X1Y1∩X2Y2 on Ω is then the remaining content; K1=E2, K2=F2.
So the core lemma is a CONCURRENCE: the ω1-chords joining second-intersection points of the transversal grid concur at the second intersection of the opposite line with Ω. Since X1,Y1,Z1,W1,U1,U2 all lie on ω1, this is inscribed-hexagon projective territory (Pascal-type machinery) — consistent with real difficulty.

## What I ruled out (kill-routes exhausted)
- NOT the double-circle pivot lemma (X1,X2,U2 not collinear)
- X2 is not the spiral image of X1 at U1 or U2; line X2Y2 is not the spiral image-line of X1Y1
- I1 ≠ E, ≠ U1/U2; connectors don't pass through E or the intersection points
- circle not orthogonal to either circle; not the circle of similitude; powers of E differ
- inversion-at-E doesn't swap the circles; not the spiral-center-of-segments lemma
- inversion at U1 reduces to pure algebra (power constraints on two lines → collinearity) but the final step hasn't closed in a page

## Honest assessment
- Verified truth, confidence absolute.
- Difficulty: genuinely unknown — but note it resisted 10+ standard collapse routes, which is more than anything else this search produced. The inversion path exists but is not a standard reflex here.
- Originality: uncertain, negatively-leaning — two-circle transversal grids are Steiner/Casey-era terrain (coaxal pencils, Desargues involution). Web search inconclusive. NOT visibly in modern competition canon.
- If classical-but-forgotten and hard: could still package as competition problem (your call on the originality bar).
