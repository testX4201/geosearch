# CANDIDATE G1 (bicentric lane) — draft statement for review — 13:55 UTC

## Verbatim machine-verified theorem
Let ABCD be a bicentric quadrilateral (both an incircle and a circumcircle) with incircle touching AB at K. Let F = BC∩AD, and let Q be the Miquel point of the complete quadrilateral. Then circles (CDK) and (FQK) meet again at a point of line AB. Verified at 50-digit precision both circles (1.76e-51, 6.92e-51); over 10 fresh random bicentric quads + 1.76e-51 mpmath. FALSE for non-cyclic tangential quads (dev ~0.2-1.7) — genuinely coupled to bicentric structure.

## Packaged statement draft (~80 words, Q hidden)
"Let ABCD be a quadrilateral inscribed in a circle Ω and circumscribed about a circle ω, and let ω touch AB at K. The circumcircles of triangles BCE and ADF, where E = AB∩CD [hmm — need care]..." — NOTE: hiding Q requires introducing it via the four Miquel circles or as "the point Q such that..." — this is the classical hard part of packaging. UNFINISHED.

## Kill-status
- NOT killed by generality test (tangential-failing)
- NOT killed by inversion-in-incircle (transforms to contact-world Varignon statement, still non-obvious)
- NOT killed by hidden fixed-point probes (circle CDK passes through no other seed)
- UNTESTED: actual synthetic solve attempt — the decisive test. Supervisor/user to attempt.
- UNTESTED: bicentric literature (cyclic literature mapped and irrelevant; this needs both circles)

## Honest weaknesses
- May decompose into a 2-step classical chain invisible to 1-step probes
- Miquel point Q in a bicentric quad is the inverse of P in circumcircle (L1 classical) — the FQK circle may secretly factor through this inversion machinery
- Family is 4-fold symmetric — sign of systematic structure, possibly easier than benchmark
