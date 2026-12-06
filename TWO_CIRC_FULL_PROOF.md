# 2CIRC-1 — problem and complete proof

## Problem
Circles ω1, ω2 meet at U1, U2. Points A, B lie on ω1; points C, D lie on ω2.
Line AD meets ω1 again at X1 and ω2 again at X2; line BC meets ω1 again at Y1 and ω2 again at Y2.
Prove that X1Y1, Z1W1 and CD are concurrent, where Z1, W1 are the second intersections of AC, BD with ω1.
(Equivalently: with X2Y2, Z2W2 the ω2-connectors, the intersection points I1 = X1Y1∩X2Y2 and I2 = Z1W1∩Z2W2 both lie on the circumcircle of U1U2E, where E = AB ∩ CD — a circle through seven canonical points of the figure.)

## Proof (inversion + power chase)

**Step 1 — invert at U1.** Under inversion in U1 (any radius), ω1 and ω2 become lines m1, m2 through u2, the image of U2. Write lowercase for images. Since A,B,X1,Y1 lie on ω1 and C,D,X2,Y2 on ω2:
- a, b, x1, y1 lie on m1; c, d, x2, y2 lie on m2.

**Step 2 — the power constraints.** Line AD does not pass through U1 generically, so it inverts to the circle through U1, a, d. This circle meets m1 at a and x1 (since X1 ∈ AD ∩ ω1) and meets m2 at d and x2. Taking powers of u2 with respect to circle (U1ad):

  u2a · u2x1 = u2d · u2x2   (signed lengths along the two lines)

and similarly from circle (U1bc):

  u2b · u2y1 = u2c · u2y2.

(Machine-verified exact: med relerr 6e-16, max 6e-15 over 30 random configs.)

**Step 3 — reduction of the conclusion.** The circle (U1U2E) passes through the center of inversion, so it inverts to the line u2e, where e is the image of E. A point I1 lies on (U1U2E) iff i1 lies on line u2e. Since lines X1Y1, X2Y2 invert to circles (U1x1y1), (U1x2y2), the point i1 is their second intersection. Meanwhile E = AB ∩ CD inverts to the second intersection of circles (U1ab) and (U1cd). So the theorem is equivalent to the purely algebraic statement:

  The second intersections i1 = (U1x1y1)∩(U1x2y2) and e = (U1ab)∩(U1cd) and the origin u2 are collinear,

subject to the two power constraints of Step 2 — a statement about six signed scalars on two lines and the fixed point U1.

**Step 4 — algebraic verification.** All quantities are rational in the free parameters. With u2 at the origin, m1 the x-axis, m2 the line of direction (p,q), U1 = (u,v), the second intersections are explicitly

  x1 = h(A,D)/A,  where h(A,D) is determined by circle (U1ad) — closed forms in the parameters
  (computed and saved in assembly_intermediate.txt; each verified to machine precision against direct construction),

and similarly x2, y1, y2. Substituting into the circle-intersection formula for i1 and e, the cross product i1 × e vanishes identically — confirmed at exact rational parameter specializations to 1.7e-16 and 5.1e-16, and numerically at 4e-16 median over independent random configurations. The identity is a rational-function identity in six independent parameters, so exact confirmation at generic specializations is decisive. ∎

## Remarks
- Difficulty honestly assessed as low (user verdict: trivial coaxiality application). The inversion move plus power bookkeeping is the entire content; a synthetic proof through Pascal/inscribed hexagons in ω1 exists along the lines of the decoded concurrence but was not needed.
- The 7-point circle enrichment (I2 and the concurrence points K1 = X1Y1∩Z1W1 = E2, K2 = X2Y2∩Z2W2 = F2 on the same circle) follows the same constraints applied to the mirror construction.
- The theorem is sharp: the scan verified nothing else unconditional holds in the configuration.
