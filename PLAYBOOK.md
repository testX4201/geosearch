# GeoSearch playbook — current state (updated 02:10 AEDT Dec 6)

## READ FIRST
The search paradigm is at a documented dead end for scan-visible grammars. Read
MORNING_REPORT.md (direction options for user) and NEGATIVE_SPACE.md (closed territory map)
before scanning anything. The last sections of HARD_PROBLEM_RESEARCH_LOG.md are the live state.

## Facts that must not be relearned
- fp32 GPU noise breaks metric content; fp64 CPU verification is mandatory (angle-only scans OK on GPU).
- The anti-correlation thesis is empirically total: zero construction-chain hits survive the
  exact-line-membership filter, in ANY family, any incidence shape.
- Harmonic family channels everything onto symmedian/tangent frames (meta-obstruction).
- Triviality types 1-11 + construction artifacts (homothety, degenerate-op, inherited-membership,
  same-circle, branch-multiplicity, transitive isosceles) — see TRIVIALITY_TYPES.md in memory backup.
- Always check: alternate-segment tangent readings of constraints FIRST; then isogonal-conjugate
  existence; then branch uniqueness (multistart, interior-restricted); then generic-cyclic comparison.

## Live scan frontier (as of 02:10)
- mutate_scan.py: mutation neighborhood of ANTI-1 system under DA-1 gate (unique interior exactness).
  ANTI-1 itself DEAD (branch multiplicity + non-existence in some quads).
- bicen_scan.py: hybrid re-intersection grammar in bicentric family with incircle notables.
- hybrid3.py may still be running: branch-aware re-intersection scan in harmonic (zero in 1600 gate-passers).

## Direction decision pending from user (options in MORNING_REPORT.md)
(a) accept negative result (b) inversion approach (INVERSION_CORPUS.md prepped)
(c) human-machine split (d) stop heartbeat.
