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


## PRIMARY PIPELINE (updated 2026-12-06 00:55 AEDT) — CPU GeoGen fleet
All scan/enumeration/invention-scan methodologies closed negative (see FINAL_REPORT.md + log). The active pipeline is now CPU GeoGen volume generation:
- 4 instances in /tmp/grun1-4 (inputs: cyclic quads with prebuilt diagonal intersections X/Y/Z at iterations 2-3, plus general quads with angle bisectors). They write Examples/Output/JsonOutput/*.json when each input completes (possibly hours).
- Miner: mine_geogen.py (repo + ~/geogen_dist/mine.py) — extracts unique theorems ranked, filtered to ConcyclicPoints/ConcurrentLines/CollinearPoints.
- TRIAGE PROTOCOL when output arrives: (1) mine all instances; (2) discard anything matching classical patterns catalogued in log (anticenter/Brokard/Steiner/Euler/pedal-circle/redo of tangent-midpoint IMOSL family); (3) test-solve survivors with absolute discipline — anything provable in a page is dead, log kill chain; (4) only report theorems that resist.
- Restart protection: ~/geogen_dist/RELAUNCH.sh rebuilds fleet after VM restart. Outputs must be copied to repo before session sleeps: cp -r /tmp/grun*/Examples/Output geogen_out/.
- Calibration: tangent-midpoint concurrence (rank ~4200) is IMOSL-known = difficulty ceiling for "low level". Rank alone is weak evidence — pedal-circle trivialities also hit 4100+.
