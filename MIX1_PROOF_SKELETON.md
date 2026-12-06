# MIX-1 proof skeleton — X1-inversion track (all ingredients machine-verified)

## Theorem (Q-free form)
Cyclic ABCD, Ω, P=AC∩BD, E=AB∩CD. ω1/ω2 = curvilinear incircles in P-wedges of arcs AB/CD (tangent to lines AC,BD, internally to Ω), X1,X2 = Ω-tangency points. T1,T2 = incircle touchpoints on AB,CD of △PAB,△PCD. Then E,T1,T2,X1,X2 concyclic (and X1,X2,F collinear as 2-line corollary via powers at F).

## Strategy: invert at X1 (arbitrary radius). Images primed.
Theorem ⟺ **E',Q',T1',T2' collinear** (since circle(E,Q,T1,T2) exists freely, X1 on it ⟺ its image is a line).

## Verified structure of inverted picture (all machine-exact):
1. Ω → line ℓ ∥ tangent at X1, containing A',B',C',D',X2'.
2. ω1 → line m ∥ ℓ (since tangent to Ω at inversion center).
3. Lines AC,BD → circles α=(X1,A',C'), β=(X1,B',D'), both tangent to m exactly at U1',V1' (dev 1e-16). Second intersection of α,β = P'.
4. Lines AB,CD → circles γ1=(X1,A',B'), γ2=(X1,C',D'); E' = their second intersection (Miquel structure of 4 collinear points with X1).
5. Incircle of PAB → gap circle tangent to α,β,γ1; T1' = tangency point with γ1. Same primed-2 version.
6. Positions rigid: T1'A'/T1'B' = (AT1·X1B)/(BT1·X1A) — elementary.
7. X2' = intersection of theorem-line with ℓ (X2 on Ω AND on 6pt circle).

## Target collinearity: E',T1',T2' (or with Q',X2').
## Open sub-problems for the synthesis:
- Characterize T1' within γ1 synthetically (gap-circle tangency in the three-circle web).
- Find the Menelaus triangle or the spiral similarity at E' that forces the collinearity.
- Classical territory: arbelos/Archimedes-twins tangent-circle chains + Miquel of 4 collinear points.

## Free lemmas (classical, verified): X1,I1,M_arcAB collinear; X1,U1,M_arcAC collinear; X1A/X1B = AU1/BV1 (tangent ratio); catalytic concycs (X1,A,I1,U1) etc; X1,X2,I1,I2 concyc (2-line Reim); X1I1 bisects ∠AX1B.
## Dead ends catalogued: inversion at E (anti-linearizes nothing for P-wedges); inversion at F same; P-inversion/anti-inversion doesn't swap ω1↔ω2; Q-spiral doesn't map ω1→ω2; angle chasing has no linear arc expression; EP-concurrencies are Brokard trivialities.
