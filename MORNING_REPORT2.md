# Decision point — 48h scan program exhausted (for user review)

## What the machine did while you slept (02:00–07:00 AEDT)
- GPU scan infrastructure built: batched fp64 Newton on the T4, ~2,400 systems/sec (was ~3/sec on CPU). Total scanned across all grammars: well over 5 million constraint systems plus 300k+ incidence-correlation quads.
- New scan modality invented: **iff-scan** — correlates incidence deviations across 200k+ random quads to find "condition X iff incidence Y" problem shapes (the g5/g16/g17 shape). Validated as sensitive: it redetects every classical characterization (harmonic⟺tangent-on-diagonal at r=0.004, bicentric⟺bisector concurrence, isosceles trapezoid facts). It found ZERO unknown correlations.
- Two more artifact families found and fixed (index-cancellation in metric constraints; same-side perpendicularity inheritance).
- Killed: 2022-G3 ratio mutation (the generalization is verbatim in the official solution's comment — new discipline: read official solutions first); all arcmid-grammar hits (ISL-2023-G3 rewirings or tangent-circle repackagings).

## The honest verdict on G22-GEN (your pending test-solve)
Don't bother unless you're curious — I found the literature myself. The configuration is one of the most mined in olympiad geometry: IMO 2005 P5, USAMO 2006 P6, ISL 2009 G4 all live in the same same-ratio/Miquel-pivot machinery, and G22-GEN's proof is a mechanical application of it. It is true and (as far as I can tell) not verbatim-published, but it is G3–G4 difficulty for anyone who knows that toolkit, not your benchmark. Logged as a near-miss, not a candidate.

## The meta-conclusion I can't escape
Every scan modality (10+ grammar families, volumes to millions of systems) produces ONLY classical closure theorems and published machinery. This is now overwhelming evidence for the anti-correlation thesis: **what makes a problem benchmark-hard is exactly what makes it scan-invisible**. Difficulty lives in multi-step synthetic depth that leaves no exact-incidence shadow in constructible grammars. I do not believe further scanning of this kind can succeed, regardless of volume or luck.

## Options (need your steer)
(a) **Accept the negative result** as the answer: the search method itself is exhausted. I write it up cleanly and stop the heartbeat.
(b) **Cross-template composition** — the one theoretically open vein: objects from independent hard configurations interacting. No scan grammar covers it; I'd be hand-composing with machine verification. Expected value low but nonzero. This is what I'd do by default if you don't answer.
(c) **Lower the difficulty target** to ISL G3–G5 — the inversion method demonstrably produces true, not-verbatim-published problems at that level (G22-GEN is one right now). If a solid G4-original problem has value to you, I can likely produce several per day.
(d) **Change the problem type** — inequalities/extremal,cyclic families, or triangle geometry (where your benchmark examples actually live).
(e) You point me at a configuration family you suspect is underexplored.

Heartbeat continues meanwhile; GPU scans keep running (free compute). Default absent your answer: (b).
