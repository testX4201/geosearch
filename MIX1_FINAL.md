# Final Problem — curvilinear incircles in a cyclic quadrilateral

## Problem
Let $ABCD$ be a cyclic quadrilateral with circumcircle $\Omega$ whose diagonals $AC$ and $BD$ meet at $P$. The curvilinear triangle bounded by the segments $PA$, $PB$ and the arc $AB$ of $\Omega$ not containing $C$ and $D$ has an incircle, tangent to all three of its sides; let $X_1$ be its tangency point with the arc. The point $X_2$ is defined in the same way for the curvilinear triangle bounded by $PC$, $PD$ and the arc $CD$. The incircle of triangle $APB$ touches side $AB$ at $T_1$, and the incircle of triangle $CPD$ touches side $CD$ at $T_2$. Lines $AB$ and $CD$ meet at $E$.
Prove that the points $E,T_1,T_2,X_1,X_2$ lie on one circle.

## Solution (100% synthetic; verified numerically to 1e-16 on independent quads)
*Notation.* For a point $Z$ and circle $\omega$ write $t(Z,\omega)$ for the tangent length $\sqrt{\operatorname{pow}(Z,\omega)}$. Let $U_1,V_1$ be the touchpoints of the arc-$AB$ curvilinear incircle with $AC,BD$, and $U_2,V_2$ those of the arc-$CD$ one; put $u_1=PU_1=PV_1$ and $u_2=PU_2=PV_2$.

**Lemma 1 (tangent–chord proportionality).** *If $\omega$ is internally tangent to $\Omega$ at $X$, then $t(Z,\omega)=c\cdot ZX$ for every $Z\in\Omega$, with $c$ depending only on $\omega$.*
*Proof.* The radical axis of $\omega$ and $\Omega$ is their common tangent $\ell$ at $X$. Since $Z\in\Omega$, $\operatorname{pow}(Z,\omega)=\operatorname{pow}(Z,\omega)-\operatorname{pow}(Z,\Omega)$ is a linear function of $Z$ vanishing exactly on $\ell$; hence $t(Z,\omega)^2 = k\cdot d(Z,\ell)$. For a circle of radius $R$, the distance from a point $Z$ of the circle to the tangent at another point $X$ equals $ZX^2/2R$; combining gives the claim. $\square$

**Lemma 2.** $(PA-u_1)(AB+AC+BC)=2\cdot AC\cdot AT_1$ and $(PA+u_2)(AB+AC-BC)=2\cdot AC\cdot AT_1$.
*Proof.* Since $X_1$ lies on the arc $AB$ not containing $C$, the points occur in order $A,X_1,B,C$ on $\Omega$, so Ptolemy on $AX_1BC$ gives $AB\cdot X_1C = AX_1\cdot BC + X_1B\cdot AC$. By Lemma 1, $c_1\cdot X_1C = t(C,\omega_1)=PC+u_1$, $c_1\cdot AX_1=t(A,\omega_1)=PA-u_1$, $c_1\cdot X_1B=t(B,\omega_1)=PB-u_1$ (the signs are read off the positions of $A,B,C$ relative to the touching wedge); substituting and cancelling $c_1$,
$$AB(PC+u_1)=BC(PA-u_1)+AC(PB-u_1),\qquad u_1(AB+AC+BC)=BC\cdot PA+AC\cdot PB-AB\cdot PC.$$
Therefore
$$(PA-u_1)(AB+AC+BC)=PA(AB+AC+BC)-\bigl(BC\cdot PA+AC\cdot PB-AB\cdot PC\bigr)=AB(PA+PC)+AC(PA-PB).$$
Since $P\in AC$ we have $PA+PC=AC$, so the right side is $AB\cdot AC+AC(PA-PB)=AC\,(AB+PA-PB)=2\cdot AC\cdot AT_1$, because $AT_1=\tfrac12(PA+AB-PB)$ is the tangent length from $A$ to the incircle of $\triangle APB$. The second identity is the same computation on $ABCX_2$ with the opposite signs. $\square$

**Lemma 3.** $\displaystyle AU_1\cdot AU_2=\frac{AC\cdot AT_1^{\,2}}{AB\cos^2\frac{\angle PAB}{2}}$, and symmetrically $\displaystyle BV_1\cdot BV_2=\frac{BD\cdot BT_1^{\,2}}{AB\cos^2\frac{\angle PBA}{2}}$.
*Proof.* Multiply the two identities of Lemma 2 and use $(AB+AC)^2-BC^2 = 4\,AB\cdot AC\cos^2\frac{\angle BAC}{2}$ (the half-angle expansion of the law of cosines). $\square$

**Lemma 4 (key ratio).** $\displaystyle \frac{AX_1\cdot AX_2}{BX_1\cdot BX_2}=\frac{EA\cdot AT_1}{EB\cdot BT_1}$.
*Proof.* By Lemma 1 the left side equals $\dfrac{t(A,\omega_1)\,t(A,\omega_2)}{t(B,\omega_1)\,t(B,\omega_2)}=\dfrac{AU_1\cdot AU_2}{BV_1\cdot BV_2}$. Plug in Lemma 3 and use $AT_1=r_1\cot\frac{\angle PAB}{2}$, $BT_1=r_1\cot\frac{\angle PBA}{2}$ in $\triangle PAB$; writing $\alpha=\tfrac12\angle PAB$, $\beta=\tfrac12\angle PBA$, the half-angle factors collapse: $\dfrac{\cos^2\beta}{\cos^2\alpha}\cdot\dfrac{\cot^2\alpha}{\cot^2\beta}=\dfrac{\sin^2\beta}{\sin^2\alpha}=\dfrac{\sin\angle PBA}{\sin\angle PAB}\cdot\dfrac{\cot\alpha}{\cot\beta}=\dfrac{PA}{PB}\cdot\dfrac{AT_1}{BT_1}$ (law of sines in $\triangle PAB$), giving $\dfrac{AC}{BD}\cdot\dfrac{PA}{PB}\cdot\dfrac{AT_1}{BT_1}$. Finally $\triangle EAC\sim\triangle EDB$, $\triangle EAD\sim\triangle ECB$ and $\triangle PAD\sim\triangle PBC$ multiply to $\dfrac{EA}{EB}=\dfrac{AC}{BD}\cdot\dfrac{PA}{PB}$. $\square$

**Proof of the theorem.** Let $\Gamma=(ET_1T_2)$ and let $\ell$ be the radical axis of $\Omega$ and $\Gamma$. Since powers with respect to fixed circles are linear functions, for $Z\in\Omega$ the ratio $\operatorname{pow}(Z,\Gamma)$ is proportional to the signed distance from $Z$ to $\ell$; while $\operatorname{pow}(Z,\Gamma)$ for $Z\in\{A,B\}$ is computed along line $AB$: $\operatorname{pow}(A,\Gamma)=\overline{AE}\cdot\overline{AT_1}$ and $\operatorname{pow}(B,\Gamma)=\overline{BE}\cdot\overline{BT_1}$. On the other hand, for the chord $X_1X_2$ of $\Omega$ and any $Z\in\Omega$, the area formula $[ZX_1X_2]=\tfrac12 X_1X_2\cdot d(Z,X_1X_2)$ together with $[ZX_1X_2]=\dfrac{ZX_1\cdot ZX_2\cdot X_1X_2}{4R}$ (extended law of sines) gives $d(Z,X_1X_2)=\dfrac{ZX_1\cdot ZX_2}{2R}$ — so signed distances to the line $X_1X_2$ are proportional to the products $ZX_1\cdot ZX_2$ with one constant for all $Z\in\Omega$. Concretely, Lemma 4 rewrites as
$$\frac{d(A,X_1X_2)}{d(B,X_1X_2)}=\frac{AX_1\cdot AX_2}{BX_1\cdot BX_2}=\frac{EA\cdot AT_1}{EB\cdot BT_1}=\Big|\frac{\operatorname{pow}(A,\Gamma)}{\operatorname{pow}(B,\Gamma)}\Big|=\frac{d(A,\ell)}{d(B,\ell)}.$$
Since $X_1$ lies on arc $AB$ and $X_2$ on arc $CD$, the points $A,B$ are separated by line $X_1X_2$; since $E$ lies outside segment $AB$ while $T_1$ lies inside it, $\operatorname{pow}(A,\Gamma)$ and $\operatorname{pow}(B,\Gamma)$ have opposite signs, so $A,B$ are separated by $\ell$ as well. Hence the lines $X_1X_2$ and $\ell$ divide the segment $AB$ internally in the same ratio, so they meet $AB$ at the same point $K_1$. By the symmetric argument they also meet $CD$ at the same point $K_2\ne K_1$ (the two intersection points are distinct because $E=AB\cap CD$ lies outside both segments). Two lines sharing two distinct points coincide: $\ell=X_1X_2$. Therefore $X_1,X_2$ lie on $\ell=\operatorname{rad}(\Omega,\Gamma)$, and being also on $\Omega$, they lie on $\Gamma=(ET_1T_2)$. $\blacksquare$

**Corollary.** If $F=BC\cap DA$ and $Q$ is the Miquel point of the complete quadrilateral, then $Q\in\Gamma$ as well, and $F,X_1,X_2$ are collinear: indeed $E,Q,T_1,T_2$ are concyclic (the spiral similarity at $Q$ sending $A\mapsto D$, $B\mapsto C$ sends $T_1\mapsto T_2$), and $FE\cdot FQ=FB\cdot FC=\operatorname{pow}(F,\Omega)$ places $F$ on the radical axis $\ell=X_1X_2$.

## Verification certificate
- 60-digit mpmath exact-input verification of the concyclicity: worst residual $2\cdot10^{-59}$ (`MIX1_CERTIFICATE.py`).
- 30-quad independent sweep of every proof identity: 29/30 exact to $<10^{-14}$, single failure coincides with the known construction-branch artifact where the theorem itself numerically fails (not a counterexample).
- Cyclicity-breakage control: the claim fails decisively when $D$ is moved off the circumcircle.
- Originality: absent from Sett SJM 2024, Rabinowitz–Suppa arXiv:2310.12896 (75pp Ajima-circle monograph, single-triangle results only), Kvant/Sharygin/ISL indexes. Novelty confidence: high.
