# Depth-first invention engine — design doc (the only untried paradigm)

## Rationale
70h evidence: forward enumeration scanning cannot reach ISL G5-G8 difficulty (anti-correlation law). The benchmark problems share: (a) iterated/deep construction chains, (b) curve-level hidden content (isogonal/pivotal cubics), (c) surface statements that don't reveal the proof skeleton. Backward invention: posit hidden structure → derive surface-visible consequences → package cleanly → test-solve.

## Prototype v1 — pivotal-cubic-backed cyclic-quad generator
Hidden structure: cyclic quad ABCD, diagonal triangle EFG (E=AB∩CD, F=AD∩BC, G=AC∩BD). Isogonal cubics of EFG wrt its own vertices: pivot P on the Euler line of EFG gives pivotal cubics; rectangular circumconics of EFG form the orthic pencil. KEY asset: EFG's geometry is the polar geometry of the circumconic of ABCD — every object has dual descriptions, giving packaging freedom.

Generator steps:
1. Pick pivot-type object P constructible in elementary quad language (e.g. orthocenter of EFG = classical Brokard point wrt O; or the Miquel point; or intersections of perpendicular bisectors).
2. The cubic through (E,F,G,P + vertices of diagonal triangle structure) passes through additional algebraically-determined points: the isogonal conjugates of line intersections. Compute WHERE the cubic meets elementary lines (sides of the quad, diagonals, Newton-Gauss line) — these intersection points are constructible in elementary language ONLY if they coincide with classical objects — usually they are NEW deep points.
3. Surface statement candidate: define those points by elementary construction chains (2-3 steps), state the incidence that the cubic membership implies (collinearity/concyclicity/tangency consequences of cubic geometry — e.g. Cayley-Bacharach consequences).
4. Forward-verify numerically; test-solve; the difficulty comes free: the proof REQUIRES recognizing the cubic, invisible from the surface.

Cost estimate: 6-10 hours for first prototype (needs cubic intersection algebra + incidence-consequence dictionary). Risk: most cubics yield no clean elementary packaging — hit rate unknown, plausibly low.

## Prototype v2 — iteration-depth generator (100-gon flavor)
Iterate a fixed construction on a cyclic quad: e.g. X_{n+1} = second intersection of line through X_n (some fixed rule) — scan for closure at small n (X_4 = X_0 or X_n hitting classical objects). Depth comes from the iteration count. Cheap to scan: 1-step algebra iterated numerically, closure test trivial. Risk: most iterations are chaotic/algebraically-degree-exploding, never close exactly.

## Decision needed from user
Whether to invest in either prototype, or accept the negative result. Default absent steering: build v2 (cheaper) then v1.
