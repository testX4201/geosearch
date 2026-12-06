# MIX-1 draft statement (Q-free, zero jargon beyond standard terms) — PENDING proof

**Problem.** Let $ABCD$ be a cyclic quadrilateral with circumcircle $\Omega$, and let its diagonals $AC$ and $BD$ meet at $P$. Denote by $\omega_1$ the circle tangent to the lines $AC$ and $BD$ which lies inside $\Omega$ in the same region as the triangle $APB$, and let $X_1$ be its tangency point with $\Omega$; define $\omega_2$ and $X_2$ similarly for the triangle $CPD$. The incircle of triangle $APB$ touches side $AB$ at $T_1$, and the incircle of triangle $CPD$ touches side $CD$ at $T_2$. Lines $AB$ and $CD$ meet at $E$. Prove that the points $E$, $T_1$, $T_2$, $X_1$, $X_2$ are concyclic.

## Notes for packaging (internal)
- Statement avoids: Miquel point Q, inversion, arc midpoints. Uses only: cyclic quad, diagonals intersection, incircles + touchpoints, curvilinear incircles (described in plain words), lines meeting at E.
- Construction count: 2 curvilinear circles + 2 incircles — at the upper edge of acceptable. Curvilinear incircle description is the jargon risk: "circle tangent to lines AC, BD lying inside Omega in the region of triangle APB" — borderline acceptable; WASANKU/Thébault terminology exists but is not standard olympiad vocabulary.
- Bonus/secondary reserve: X1,X2,F collinear (F = AD∩BC) — follows in 2 lines once main result proved (radical axis). Could be part (b) or a remark.
- Difficulty evidence: resisted 10+ hours of dual-session synthetic attack; inversion-at-E/F kill vectors fail structurally; no ≤5-line collapse; Brokard/pole-polar/arc-midpoint artifact filters all cleared.
- Verification: 60-digit exact worst 3.9e-61; 98/100 fp64 random quads machine epsilon; cyclicity essential (control 2% perturbation breaks).
