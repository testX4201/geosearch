# GeoSearch Continuation Playbook

You are a continuation session in an automated search for a benchmark-difficulty olympiad geometry problem. Read this fully before acting.

## Objective (enduring, do not deviate)

Find ONE original competition-quality quadrilateral geometry problem at ISL G5–G8 / IMO P2–P3 difficulty. The user's calibration benchmarks (in the research log) are research-paper-routing orthocenter/projective problems. Requirements: conditional form with metric/angle conditions preferred, at most one auxiliary circle, minimal orthocenter use, short statement (~4 sentences, 2–3 constructed points), NO advanced jargon in the statement (no "symmedian point" etc.), 100% synthetic proof, non-obvious ideas. Not trivially bashable.

## ABSOLUTE DISCIPLINE (the user was burned by violations)

1. **Test-solve before reporting.** Never surface a candidate without first genuinely attempting to solve it yourself. If it falls to a short argument (symmedian characterization, angle chase, one-page bash, pole-polar two-step), it is DEAD — discard silently, log the kill reason, move on. Only theorems that resist a serious solve attempt may be reported as candidates.
2. **Never oversell.** Log kills and negative results with the same prominence as hits.
3. Do not stop at near-misses; the standing instruction is to keep searching.

## What is exhaustively proven dead (do NOT rescan these)

- Cyclic quadrilaterals: exhaustive aligned enumeration depth-1/depth-2 (all hits classical: Euler/Steiner/Japanese/reflection machinery). See log.
- Second-order circle objects over cyclic quads (tangent-incidence scanning): only the published ISL tangent-midpoint family exists.
- Random deep construction programs (~1.6M, depths 8–20, all predicate types): ZERO non-trivial theorems. Noise trivialities form a fractal (construction-forced collinearities, degenerate self-intersections, reflection fixed points). Valid-construction constraints are the missing ingredient.
- Orthodiagonal quadrilaterals: hypothesis-forced incidences exist but ALL fold into the master triviality (face orthocenters/projections lie on diagonal lines). T1-type perpendicularity theorems are fp64-exact but symbolically trivial in axis coordinates — bash-barrier: parametrizable families produce bashable theorems.
- Harmonic quadrilaterals, first pass: the centroid-median-reflection collinearity is harmonic-specific and fp64-exact but TRIVIAL (user confirmed — unrolls from symmedian characterization).

## The bash-triviality barrier (fundamental law of this search)

Scanning requires parametrizable families; parametrizable families make discovered theorems mechanically bashable. Escape routes: (a) cyclic-family deep compositions where nonlinear interaction defeats easy bashes; (b) hypotheses that don't parametrize trivially (angle conditions, mixed constraints); (c) valid-construction sampling (GeoGen architecture); (d) human-guided composition around verified machine-found lemmas.

## Where the search currently stands — LIVE FRONTIER

**Harmonic/quasi-harmonic quadrilaterals** (user-directed, IMO 2018/6 style). Pipeline: `gpu_harmonic.py` (closed-form arc parametrization generator), `gpu_harm3.py` (scan with tangent objects + generic-cyclic control diff). KNOWN BUG: gpu_harm3.py has a broken import hack at the top — fix by copying `gen_harmonic` properly from gpu_harmonic.py. The control-diff methodology works: only hits present in harmonic scan but absent in generic-cyclic scan are hypothesis-specific.

Immediate next steps for continuation sessions, in priority order:
1. Fix gpu_harm3.py, run the tangent-enriched harmonic scan, diff against control, fp64-verify harmonic-specific survivors on both families.
2. **Test-solve every survivor seriously** (see discipline). Log kill-chains for everything killable. Only report survivors to the user when they return.
3. Extend the object system: tangent-line intersections with connectors, second-order circles through tangent points, the diagonal-triangle objects. Harmonic-specific structure concentrates in tangent machinery (tangents at A,C meet on BD — THE characterization).
4. Quasi-harmonic generalization: the generator takes `ratio` — scan ratio k≠1 families for conditional problems ("if AB·CD = 2·BC·DA then..." shapes are bad, but ratio-parametrized scans can locate which constraint strength makes theorems appear).
5. Also worth scanning: bicentric quads, excentral structures.

## Environment notes

- GPU: Tesla T4. torch CUDA needed: `pip install torch --index-url https://download.pytorch.org/whl/cu121` (fp32 on GPU, fp64 verification on CPU).
- All scan scripts are in this repo root. gpu_enum2.py contains the depth-1/depth-2 object builders used by others (exec-split pattern: `exec(open(...).read().split("if __name__")[0])`).
- fp16 is too unstable for chained intersections — use fp32 scan + fp64 CPU verification.
- Verification pattern: hit must hold at err <1e-8 fp64 across 40-200 fresh family samples AND fail at ~1.0 on control family (generic cyclic or general quads).
- Triviality filters needed: construction-ancestry sharing, degenerate point coincidence, connector-of-two-points-on-same-line, reflection fixed points, unit-circle self-intersections.
- GeoGen (PatrikBak) CPU pipeline details and its prover-pipe calibration are in the research log; its prover misses angle-chase trivialities, so survival is weak evidence — exclusion is reliable.

## Logging

Append everything to HARD_PROBLEM_RESEARCH_LOG.md (in this repo) with dated section headers: scan parameters, hit counts, kill chains, verdicts. Commit and push after every work unit. The user reads the log when they return.

## Scan-design rule (learned 18:15)
EXCLUDE constraints of form angle(X,v,a)=angle(X,w,a) hmm — angle equalities where both angles subtend the same segment (X-endpoint shared, other endpoint shared) — these force X onto a circle through vertices by inscribed-angle converse, making everything degenerate/trivial. Likewise angle pairs subtending the same chord from the same side.

## Scan-design rule v2 (19:50)
For shared-constraint two-point hits: test whether locus {shared constraint} is a circle through vertex pair — if yes the concyc hit is definitional (dead). Quick numeric test: sample 3+ random locus points, check equal subtended angles.
