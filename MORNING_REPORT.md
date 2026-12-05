# GeoSearch — honest state of the search (for user, Dec 6 morning)

## Bottom line
After ~30 scan grammars and on the order of 10^6 tested configurations across 48 hours:
**no surviving candidate.** Every numerically-exact incidence found in every grammar
class has collapsed to either (a) a classical closure theorem, (b) a triviality type
(1–11), or (c) a construction artifact (inheritance/degeneracy/homothety).
The final filter result is the strongest form of the negative: of ~163 deduplicated
adjmet-specific chain hits and concurrence hits, ZERO survive the exact-line-membership
filter — every single one has terminal objects lying exactly on seed-pair lines in all
instances, i.e. pure algebraic inheritance, not content.

## What is now certain (not speculation)
1. **Anti-correlation thesis, empirically total**: in constructible grammars (straightedge-
   compass-style op chains, angle-constraint points, natural-object clouds), scan-visible
   truth is shallow truth. Exact numerical incidence ⟺ algebraic inheritance or closure.
   Depth and scan-visibility anti-correlate across everything tested.
2. **The harmonic family is a trap**: its symmedian/tangent structure channels every
   constraint-system point onto classical frames (meta-obstruction). Closed.
3. **Non-classical families (adjacent-product) have no structure to find**: hits there are
   artifacts too, and there is no literature to leverage even if one survived.
4. **Grammars closed this week** (details in HARD_PROBLEM_RESEARCH_LOG.md + NEGATIVE_SPACE.md):
   2-angle-constraint systems in all cyclic families; orthodiagonal family; pedal/feet
   constructions (isogonal closure); natural-object clouds in harmonic/tangential/arcmid
   families; metric equalities; mixed angle+metric; chain scans to depth 5 in both classical
   and non-classical families; concurrence shape; isogonal-pair relations.

## The one structural conclusion worth keeping
Difficulty in real ISL G5-G8 problems does not live in scan-visible exact incidences of
simple grammars. It lives in multi-stage constructions whose intermediate objects are
NOT algebraically inherited — typically involving constraint-defined points interacting
with re-intersections in ways whose truth is not algebraic-inheritance-exact in the
constructible sense (or is exact but only provable through long chains of increasingly
non-obvious lemmas). A scan cannot distinguish those because the inheritance artifacts
dominate the hit stream by orders of magnitude, and filtering them requires structural
judgment per hit.

## Options from here (your call)
(a) **Accept the negative result for this method** — the search itself is a result:
    the map of what doesn't work is complete and documented, publishable-quality negative space.
(b) **Inversion approach** — extract grammar shapes from actual ISL G4-G8 problems and
    scan only the exact structural shape of known hard problems with mutated parameters.
    Difficulty is inherited from the template; novelty comes from mutation distance.
    Risk: mutated hard problems are usually false or trivially broken; hit rate may be
    extremely low, but any survivor has a mechanism for real difficulty. This is the only
    untried direction with a working mechanism for difficulty preservation.
(c) **Human-machine split** — you propose configuration seeds you suspect (your intuition
    beats the scan grammar design); I verify/test-solve/filter at machine speed.
(d) **Stop the heartbeat** — I delete the reminder and the search ends with the
    negative-space documentation as the deliverable.

Scans still running in background: chain_adj.py, chain_conc.py (volume, expectation ~0).
All state: github.com/testX4201/geosearch + memory backup.
