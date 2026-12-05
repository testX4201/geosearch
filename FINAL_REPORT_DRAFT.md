# GeoSearch — Honest Negative-Result Report (draft, ~47h machine search)

## Verdict
No surviving candidate at benchmark difficulty (ISL G5–G8 / IMO P2–P3). Best near-miss: H2-1, analyzed below. This report states what was searched, why everything died, and what the search implies.

## What was searched (all to closure)
15+ scan classes across 7 quadrilateral families, GPU-accelerated (Tesla T4), all hits fp64-verified with dense multistart branch analysis:
- Families: generic cyclic, harmonic (3 independent scan paradigms), quasi-harmonic, tangential, orthodiagonal (comprehensive single-X grammar), bicentric (Fuss-porism generator, verified exact), plus two-point coupling scans.
- Grammars: vertex-angle incidences, X-angle constraints with ratio conditions (the full deduped space), conditional points (IMO 2018/6 object class), construction-derived points (reflections, pedal circles, midpoints), metric-only constraints, power/product constraints, two-point coupled systems.

## Kill taxonomy (every hit died one of these deaths)
1. **Inscribed-angle/arc degeneracy** — cyclic-family angle incidences are arc-chases.
2. **Alternate segment theorem** — tangent structures collapse.
3. **AA-similarity + Apollonius + radical-axis** — mixed angle-ratio systems bash in one page.
4. **SAS two-liner** — ratio endpoints adjacent to constrained angles.
5. **Branch multiplicity** — exactness holds only on one of several constraint-satisfying branches, with no olympiad-natural exclusion (DG-1, SYS2, SYS3 all died here).
6. **Classical rediscovery** — the deepest kills: pedal concyclicity was the eight-point circle (orthodiagonal); conditional-point exactness was IMO 2018/6 itself; H2-1 was the Brocard point. Everything exact in harmonic quads terminates in Brocard-Tucker theory (1880s–1917).

## The best near-miss: H2-1
In harmonic ABCD: X inside with ∠XAB=∠XDA and XB/XD=AB/CD ⟹ ∠AXB+∠CXD=180°.
Evidence was strong: fp64 machine-floor exactness; harmonic condition essential (generic cyclic quads fail at 0.3–2.2 rad); spurious branches cleanly separated (obtuse ∠AXB 138–162° vs exact 78–109°). The sine-rule test-solve did NOT immediately crack it — sin(XBA)·sin(XAD)=sin²θ·CD/AB entangles four angles.
**Why it's dead**: X is exactly the Brocard point (distance 0.0000 to numerically solved equiangular Brocard point in all instances). The arc relations (∠AXD=∠BCD, ∠BXC=∠BAD), the containment in the circle with diameter OE, and the conclusion are all classical Brocard-Tucker theory. A geometer recognizing the configuration solves it immediately; the configuration is 140 years mined.

## The structural lesson
Exact incidences in low-degree constraint grammars live on thin loci, and thin loci in classical quadrilateral geometry are exactly what two centuries mined. Exactness and triviality have the SAME cause: forced alignment forces both the conclusion and the short proof. Benchmark-difficulty novelty requires constraint systems whose solution structure is unique BY DESIGN (IMO 2018/6's X is defined by the constraints themselves) — difficulty lives in the definition being nonconstructive, not in the incidence being exotic. Equality-only scanning provably cannot find this class.

## What would actually work (untried, in order of expected value)
1. Reverse-scan: start from known-hard synthetic configurations (symmedian chains, isogonal conjugacy webs) and scan for instances where intermediate objects gain extra exact properties.
2. Scan conditional-DEFINITION spaces: points defined by extremal/minimization properties rather than angle equalities.
3. Asymmetric 3+ point constructions with role differentiation (benchmark problems are never symmetric).
Each is a substantially larger implementation than anything in the 47h scan program.

## Machinery validation
The scan machinery is proven correct by rediscoveries: IMO 2018/6 (exact angle sum in harmonic quads, fails in generic), the eight-point circle, the Brocard circle with diameter OE. The negative results are evidence, not broken tools.
