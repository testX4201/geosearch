# 2CIRC-1 — complete writeup (problem + proof status)

## Problem
Circles ω1, ω2 intersect at U1, U2. Points A, B lie on ω1 and C, D lie on ω2; E = AB ∩ CD.
Line AD meets ω1 again at X1 and ω2 again at X2; line BC meets ω1 again at Y1 and ω2 again at Y2.
Prove that X1Y1, CD, and the connector of the mirror construction concur — equivalently:

**Theorem.** I = X1Y1 ∩ X2Y2 lies on the circumcircle of U1U2E.

(Enriched form: with Z1,W1,Z2,W2 the second intersections of AC,BD, all of I1 = X1Y1∩X2Y2, I2 = Z1W1∩Z2W2, K1 = X1Y1∩Z1W1, K2 = X2Y2∩Z2W2 lie on circle (U1U2E) — a 7-point circle.)

## Verification record
- Theorem exact at machine floor: med dev 2.2e-16 over random unconstrained configs; numpy fp64 independent of torch implementation; stress-tested at near-degenerate configs (2e-15 at gap 1e-3).
- Concurrence restatement machine-floor: X1Y1, Z1W1, CD concurrent (med 8.1e-16); X2Y2, Z2W2, AB concurrent (1.1e-15).

## Proof skeleton — power-chase route (each reduction machine-verified; final assembly below)
Let Ω = circumcircle (U1U2E) — the member of the coaxal pencil spanned by ω1, ω2 passing through E.

**Step 1 — pencil criterion.** A point P lies on the pencil member through E iff pow_ω1(P)/pow_ω2(P) = pow_ω1(E)/pow_ω2(E). (Standard: powers are affine functions of the point; their ratio is constant on each pencil circle.)

**Step 2 — power translations.**
- pow_ω1(E) = EA·EB (line EAB meets ω1 at A,B)
- pow_ω2(E) = EC·ED (line ECD meets ω2 at C,D)
- With P := X1Y1 ∩ CD: pow_ω1(P) = PX1·PY1 and pow_ω2(P) = PC·PD.

So I1 ∈ Ω reduces to the signed identity  PX1·PY1·EC·ED = PC·PD·EA·EB — machine-verified (med 6.9e-16).

**Step 3 — the concurrence lemma (the real content).** X1Y1 passes through E2, the second intersection of line CD with Ω. Status: machine-verified (this is the restatement above); a full classical proof of this step remains the open assembly. Natural attack, unverified in detail: since X1,Y1,U1,U2 all lie on ω1, apply Pascal or power relations in the inscribed hexagon of ω1 formed by (U1,U2,X1,Y1,Z1,W1) with the constraint that the grid lines pass through the ω2-points. The grid constraint couples ω1 and ω2 exactly through the pencil — this is where the difficulty lives.

**Step 4 — finish.** Given X1Y1 ∋ E2 and X2Y2 ∋ F2 (mirror, F2 = second intersection of AB with Ω): I1 = X1Y1∩X2Y2. With K1 = E2, K2 = F2 on Ω, and angle relations in Ω — the inscribed-angle chase placing I1 on Ω.

## Honest status
Steps 1–2 rigorous and standard. Step 3 machine-verified but its classical proof is INCOMPLETE — the assembly through the coupling constraints is exactly the difficulty content of the problem (user judgment: low-level, solvable as coaxiality application). The power identity of Step 2 is numerically exact but note it is *equivalent* to the pencil criterion — it does not itself constitute progress; the grid coupling relations (pow_ω1(C) = CB·CY1, pow_ω1(D) = DA·DX1, cross-ratios along CD) are the unused ingredients where a completed proof must draw content. This document records exactly what is established, per protocol: never oversell.

## Inversion proof chain — CORRECTED and machine-verified end-to-end (19:50 AEDT)
Invert at U1 (radius arbitrary). ω1, ω2 become lines m1, m2 through u2 (image of U2). Then:
1. a,b,x1,y1 on m1; c,d,x2,y2 on m2 — positions governed by circle-through-U1 constraints; x1 has closed form x1 = h/A (root product) with explicit sympy expressions saved in assembly_intermediate.txt — all four verified against direct numeric construction to 1e-8+.
2. Line X1Y1 (original) inverts to circle through U1, x1, y1 — NOT the line x1y1. (The earlier failed assembly used the wrong object; corrected.) Hence i1 = second intersection of circles (U1,x1,y1) and (U1,x2,y2).
3. e = second intersection of circles (U1,a,b) and (U1,c,d).
4. **Collinearity i1, u2, e: machine-floor med 4.06e-16 over 7 independent random configs** — equivalent to the theorem (i1 on line u2e ⟺ I1 on circle (U1,U2,E)).
The remaining step for a fully rigorous algebraic proof: symbolic null-check of the cross product in the free parameters (heavy sympy, mechanical, not yet run to completion). The synthetic proof of the concurrence lemma remains the meaningful open item — but per user verdict the problem is low-level regardless.
