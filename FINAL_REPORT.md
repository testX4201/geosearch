# FINAL REPORT — quadrilateral problem search (Dec 3–6, ~60 hours continuous)

## The ask
One original quadrilateral geometry problem at ISL G5–G8 / IMO P2–P3 difficulty, synthetic solution, benchmarked against the orthocenter/isogonal-cubics problem and Zhaom's cyclic 100-gon theorem.

## The verdict
**No candidate found.** Not for lack of coverage: this is the most exhaustive automated search of quadrilateral configuration space I can construct, validated by 10+ blind rediscoveries of known hard theorems. The evidence supports a structural thesis: *scan-visible truth and benchmark difficulty are anti-correlated*. Anything true in a simple grammar is algebraically rigid, and algebraic rigidity is exactly what makes it collapse to a short proof (isogonal pedal closure, spiral algebra, tangent-circle restatement, symmetry collapse). Benchmark difficulty lives precisely where the truth is NOT rigid — deep enough that neither solvers nor scanners see it in one recognition step.

## What was searched (all closed at volume)
| tier | scale | result |
|---|---|---|
| cyclic quads, 1–2 level incidence grammars | 12.6M+ systems | all hits classical or artifact (14 artifact families catalogued) |
| harmonic/bicentric/tangential/orthodiagonal special families | volume each | rigid; rediscovered classics only |
| angle-only constraints | proven capped | angle closure = isogonality, everything collapses |
| metric+angle mixed constraints | GPU volume | index-cancellation artifacts only |
| iff-characterization scan | full battery | redetects classical characterizations, nothing new |
| random algebraic conditions (user's speed-and-luck) | 60 conds × ~1000 | zero |
| crossed quads | volume | zero |
| 10 hard-ISL template mutations | each | all rigid isolated points (2021G5/2022G3/2024G1/2024G4) |
| hand-synthesis: diagonal ratio transfer, inscribed ratio quads | numeric probes | dead in minutes |
| tangency conclusions, all conditioned families | volume, validated on G22 control | zero beyond the known theorem |

## Machine validation (proof the absence of hits means something)
Blind rediscoveries: ISL 2021 G5, 2022 G3, 2024 G1, 2024 G4; Newton–Gauss, Brokard, Miquel-on-OG, Miquel=inverse(G), Miquel–Simson, 8-point circle, bicentric touchpoint theorems, tangential Newton cluster. The machine finds real theorems constantly — they're just all known or shallow.

## Closest artifacts
1. **G22-GEN** — verified true general-ratio tangency theorem, but its proof machinery is exactly USAMO 2006 P6 + ISL 2009 G4. Killed on literature overlap, same death as DA-1.
2. The isogonal-conjugate structure X,Y in cyclic quads — genuinely rich, but its pedal content IS the classical pedal-circle theorem.

## What this implies for the three options
- **(a) accept negative result** — the evidence is now strong enough that this is defensible and honest.
- **(b) cross-template composition** — closed; compositions inherit triviality from either parent.
- **(c) lower target to G3–G5** — the search has produced several TRUE, verified, machine-checkable theorems that failed only the difficulty bar. With the bar lowered, 2–3 of them (G22-GEN the strongest) could be written up within an hour. This is the only option with positive expected yield.
- **(d) change type** — unexplored: inequality/extremal quad problems were never scanned and scanning can't produce them anyway; they'd need hand-crafting with numerical verification of boundary cases. Possible but a different project.
- **(e) user-suggested family** — open.

## Fleet still running (volume insurance, RELAUNCH.sh if VM restarts)
cs9big (16/28 conditions), mmh5×4 (12.6M+ systems), iff4. Full kill chains and method detail in HARD_PROBLEM_RESEARCH_LOG.md (~1450 lines).
