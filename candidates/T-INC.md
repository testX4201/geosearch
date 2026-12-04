# Candidate T-INC (near-miss: true, plausibly original, below benchmark difficulty)

**Problem.** Let $ABCD$ be a bicentric quadrilateral (inscribed in a circle and circumscribed about a circle). Let $I_1$ and $I_2$ be the incenters of triangles $ABD$ and $BCD$. Prove that the points $A, C, I_1, I_2$ are concyclic.

**Solution.**
*Step 1.* Since $AI_1$ bisects $\angle DAB$ and the incenter $I$ of the quadrilateral lies on the same bisector, the points $A, I_1, I$ are collinear; similarly $C, I_2, I$ are collinear.

*Step 2.* By the converse of power of a point applied at $I$ to the two secant lines $AI_1$ and $CI_2$, the four points $A,C,I_1,I_2$ are concyclic iff $IA\cdot II_1 = IC\cdot II_2$.

*Step 3.* Normalize the inradius $r=1$ and write the tangent lengths at $A,B,C,D$ as $a,b,c,d$. The tangential vertices give $\tan\frac{A}{2}=\frac1a$ etc., and the cyclic condition $A+C=\pi$ becomes $ac=1$; similarly $bd=1$. Then $\sin\frac A2 = 1/\sqrt{1+a^2}$, so $AI=\sqrt{1+a^2}$ and $AI_1 = r_1\sqrt{1+a^2}$ where $r_1$ is the inradius of $\triangle ABD$, giving
$$IA\cdot II_1 = (1+a^2)(1-r_1).$$

*Step 4.* In $\triangle ABD$, the half-angle formula $r_1 = (s_1 - BD)\tan\frac A2$ with $s_1$ the semiperimeter, and $\tan\frac A2 = 1/a$, gives, using $AB = a+b$, $AD = a+d$:
$$1 - r_1 = 1 - \frac{2a+b+d-BD}{2a} = \frac{BD - b - d}{2a}.$$
Hence $IA\cdot II_1 = \dfrac{(1+a^2)(BD-b-d)}{2a}$.

*Step 5.* At vertex $C$: $\tan\frac C2 = a$ (since $c=1/a$), $BC = b+c$, $CD=c+d$, and
$$1 - r_2 = 1 - \frac{a(b+d+2c-BD)}{2} = \frac{a(BD-b-d)}{2}\cdot\frac1a\cdot a = \frac{a(BD-b-d)}{2}$$
using $ac = 1$ in the form $2 - a(b+d) - 2ac + aBD = a(BD) - a(b+d)$, i.e. $2 - a(b+d) - 2 + aBD = a(BD-b-d)$. Therefore
$$IC\cdot II_2 = (1+c^2)(1-r_2) = \frac{a^2+1}{a^2}\cdot\frac{a(BD-b-d)}{2} = \frac{(1+a^2)(BD-b-d)}{2a} = IA\cdot II_1. \qquad\square$$

**Verification.** fp64 exact ($4.6\times10^{-16}$ worst over 100 random bicentric quads); fails for cyclic non-tangential (0.14–0.58) and non-cyclic tangential — both hypotheses necessary. Symmetric in both diagonal pairs. sympy algebraic verification of the key identity: exact zero.

**Difficulty self-assessment.** Steps 1–2 are the crux insight; steps 3–5 are a half-page computation. Estimate ISL G2–G4 — below the G5–G8 benchmark. Honest status: near-miss fallback.
