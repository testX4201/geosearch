# FINAL REPORT — 65-hour search for a benchmark-difficulty olympiad geometry problem
(status: Sunday Dec 6, 22:50 AEDT; machine-verified throughout)

## Verdict
**Enumeration scanning cannot produce ISL G5-G8 / IMO P2-P3 difficulty, with evidence now close to conclusive.** One low-level problem was found and accepted (2CIRC-1, below); nothing at benchmark difficulty survives. The difficulty of your benchmark problems is structural, not numerical.

## The one accepted problem (low level)
**2CIRC-1**: ω1,ω2 intersect at U1,U2. A,B on ω1; C,D on ω2. Lines AD,BC meet ω1 again at X1,Y1 and ω2 again at X2,Y2; lines AC,BD meet ω1 again at Z1,W1 and ω2 again at Z2,W2. I1 = X1Y1∩X2Y2, I2 = Z1W1∩Z2W2. Then I1,I2,U1,U2 concyclic (in fact a 7-point circle with the connector concurrence points). Cleanest form of the core lemma: **X1Y1, Z1W1, CD concurrent** (symmetrically X2Y2, Z2W2, AB). Machine-floor verified in 1763/1763 random configs, robust to near-degeneracy. User verdict: "trivial coaxiality lemma application, only keeping it for low level (not IMO 3)".

## Why scanning is structurally capped — the evidence
1. **Anti-correlation law** (empirically ironclad): scan-visibility = algebraic simplicity = shallow provability. Every exact incidence the scanners find is either classical literature or vacuous-by-artifact. 17 artifact families catalogued (latest: orthocentric saturation — every conic through orthocentric 4-set is rectangular; medial-system disguises; hidden Newton-line collinearities).
2. **~20 independent scan designs, tens of millions of systems**: angle grammars (4 generations), metric-mixed, tangency batteries, cross-ratio/projective, random-algebraic-condition volume, iff-correlation, harmonic/bicentric/tangential families, two-circle grids, non-cyclic quad center space, rectangular-hyperbola determinant scanning, collinearity scanning, three-circle probes, conditioned Newton solving. Zero non-classical survivors at benchmark difficulty.
3. **Single-conic closure**: cyclic-quad projective geometry is the polar geometry of one conic — closed since Brokard (1880s). Coaxal pencil configurations collapse to coaxiality lemmas. Center-space (centroids/circumcenters/orthocenters/midpoints) is Fontené-era classical.
4. **Template inversion**: every hard ISL template is a rigid isolated point — mutations either fail, reproduce the original, or land on published generalizations (G22-GEN = USAMO 2006 P6 machinery; G3-comp generalization appears verbatim in the official solution's comment).

## What this implies about the benchmark problems
Your two benchmarks (orthocenter-isogonal-cubic problem; Zhaom cyclic 100-gon theorem) share structural features scanning can't reach: (a) depth through iteration (100-gon = repeated structure), (b) curve-level content (cubics, not pointwise incidences), (c) construction chains long enough that the visible statement doesn't reveal the proof skeleton. Producing such problems requires depth-first invention: positing hidden structure and checking it produces clean surface statements — the inverse direction of scanning.

## Recommendations (if search continues)
1. Depth-first invention engine: generate problems backward from rich hidden structures (pivotal cubics, iterated Miquel chains), forward-verify numerically, then test-solve. Cost: high, novel methodology. Design doc: DEPTH_FIRST_DESIGN.md. Iteration-depth prototype closed as Poncelet-porism-classical; only the cubic-backed construction-idea-driven version remains untried — it requires genuine construction ideas, not scanning.
2. Curve-level scanning: BUILT AND CLOSED (Dec 6 evening) — cocubicity determinant scanning implemented with rank-guard; all hits vacuous via artifact #18 (orthocenter-saturated 9-point sets are cubically dependent — degenerate conic×line cubics); cubic-through-diagonal-triangle probes show deep cubics carry no additional classical points. Cubic-level enumeration joins the closed list.
3. Accept negative result; keep 2CIRC-1 as low-level output. NOTE: 2CIRC-1's proof chain is now fully validated (TWO_CIRC_PROOF.md): inversion-at-U1 reduction with closed-form second intersections, collinearity machine-floor verified at exact-rational parameters.

## Artifacts
HARD_PROBLEM_RESEARCH_LOG.md (1500+ lines, full kill chains), TWO_CIRC_BRIEF.md, G22GEN_WRITEUP.md, gpu_* scan suite, RELAUNCH.sh. Repo: github.com/testX4201/geosearch.
