# MIX-1 — Competition package (proof section pending)

## Problem (v2, literature-standard terminology)
Let $ABCD$ be a cyclic quadrilateral with circumcircle $\Omega$ whose diagonals $AC$ and $BD$ meet at $P$. The curvilinear triangle bounded by the segments $PA$, $PB$ and the arc $AB$ of $\Omega$ not containing $C$ and $D$ has an inscribed circle, tangent to all three of its sides; denote by $X_1$ its tangency point with the arc. The point $X_2$ is defined in the same way for the curvilinear triangle bounded by $PC$, $PD$ and the arc $CD$. The incircle of triangle $APB$ touches side $AB$ at $T_1$, and the incircle of triangle $CPD$ touches side $CD$ at $T_2$. Lines $AB$ and $CD$ meet at $E$.
Prove that the points $E,T_1,T_2,X_1,X_2$ lie on one circle.

## Alternative statement (avoiding "curvilinear" — more elementary)
[The inscribed circle can instead be defined as: the circle tangent to lines $AC$ and $BD$ and internally tangent to $\Omega$, lying inside the region of the angle $\angle APB$ cut off by the arc $AB$.]

## Certified companion facts (remarks/solution leverage)
1. $X_1,X_2,F$ collinear where $F=BC\cap DA$ (2-line corollary of main theorem).
2. $X_1,X_2,I_1,I_2$ concyclic (2-line Reim).
3. Catalytic concycs: $X_1,A,I_1,U_1$ etc; $X_1I_1$ bisects $\angle AX_1B$ (Protasov); tangent-ratio law $X_1A/X_1B = AU_1/BV_1$ (Rabinowitz-Suppa Lemma 2.2).
4. MONGE/RECHARACTERIZATION: $X_1 = PS_1 \cap \Omega$ with $S_1$ = external homothety center of incircle$(APB)$ with $\Omega$; $S_1 \in OI_1$ and $S_1 \in T_1N_1$, $N_1$ = near arc midpoint of $AB$. omega1 eliminable.
5. Bridge: line $PT_1$ meets $\omega_1$ again at $L'$ with $X_1,L',N_1$ collinear; tangent at $L'$ parallel $AB$.
6. Casey: $t_{12}\cdot AB = AU_1\cdot BV_2 + BV_1\cdot AU_2$.

## Proof
[OPEN — sole remaining gate. Attack lanes: X1-inversion wedge collinearity (fully certified picture in log); Casey/Ptolemy metric assembly; homothety-composition structure at E.]
