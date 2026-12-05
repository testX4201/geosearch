# Inversion corpus — structural motifs of hard olympiad geometry problems
# (for mutation-scan approach if user picks direction (b); shapes from memory, verify exact statements before use)

## Motif M1: IMO 2018/6 (verified exact)
harmonic quad ABCD (AB*CD=BC*DA), X interior with ang XAB=ang XCD, ang XBC=ang XDA (opposite-vertex pairing, consistent cyclic direction) -> ang BXA + ang DXC = 180.
MUTATION SPACE: constraint pairings (DA-1 was one — dead by machinery overlap), conclusion objects (re-intersections, midpoints, E/Tac/Tbd involvement), family condition variations.
SCAN STATUS: pairing mutations largely exhausted by da/xy5 scans (all dead). Conclusion-object mutations = hybrid scan (running, zero so far).

## Motif M2: tangent + side-intersection + midpoint chains (ISL 2023 G6 shape, approximate)
triangle/cyclic config; tangent line at vertex meets opposite side; midpoints of resulting segments; line through midpoints re-meets circle/sides; prove collinearity or angle equality.
KEY STRUCTURAL FEATURE: 3+ stage construction where stage-2 objects are intersections of stage-1 objects with LINES (not circles), and the conclusion involves a stage-3 object.
SCAN STATUS: chain scans cover this shape but hit inheritance wall — mutation of a SPECIFIC true instance may escape because difficulty is template-inherited.

## Motif M3: isogonal-conjugate configurations in quadrilaterals (orthocenter benchmark shape)
isogonal cubics/rectangular hyperbola through vertices; user benchmark orthocenter problem routes through these.
SCAN STATUS: isogonal-pair scan done — only closure relations. BUT the benchmark's difficulty comes from the cubic/hyperbola structure itself, invisible to pointwise scanning. Represents a hard limitation: incidence scans can't see curve-level content.

## Motif M4: Zhaom cyclic 100-gon (projective benchmark)
projective incidence in large cyclic configurations — Pascal/degenerate-conic territory. Quadrilateral exam-shaped versions could exist as projection-collapsed special cases.
SCAN STATUS: untested — concurrence scan is adjacent but artifact-dominated.

## Inversion scan design (ready to implement on user approval)
1. encode M1/M2 templates parametrically with exact constraint structure;
2. mutate exactly one numerical/structural parameter per instance (pairing permutation, midpoint->ratio point, tangent->chord, vertex relabeling);
3. test mutated hypothesis fp64 across instances; survivors get immediate test-solve (template machinery available) + novelty distance measurement (edit distance from template);
4. expected cost per survivor: unknown, possibly zero survivors exist — but it's the only direction with a mechanism for preserving difficulty.
