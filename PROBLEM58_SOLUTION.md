# Problem 58

Let \(ABCDEF\) be a convex tangential hexagon such that \(A,B,C,D,E\) are concyclic and
\(\angle CDE=\angle DAF\). Prove that
\[
AC\cdot BE=AE\cdot CD.
\]

## Draft synthetic solution

Write \(I\) for the incenter and let the incircle touch
\(AB,BC,CD,DE,EF,FA\) at \(T_1,T_2,T_3,T_4,T_5,T_6\), respectively.
All angles in the angle-chasing part are directed modulo \(180^\circ\).

### 1. The contact-arc consequence of the angle condition

For a vertex formed by the tangents at two consecutive contact points, the interior angle and the corresponding contact arc are supplementary. Put
\[
g_1=\widehat{T_6T_1},\quad g_3=\widehat{T_2T_3},\quad g_4=\widehat{T_3T_4}.
\]
Thus
\[
g_1=180^\circ-\angle FAB,\qquad
g_3=180^\circ-\angle BCD,\qquad
g_4=180^\circ-\angle CDE.
\]
Since \(ABCD\) is cyclic,
\[
\angle DAB+\angle BCD=180^\circ.
\]
Also \(\angle FAB=\angle FAD+\angle DAB\), while the hypothesis gives
\(\angle FAD=\angle DAF=\angle CDE\). Hence
\[
\angle FAB+\angle BCD-\angle CDE
=\angle DAB+\angle BCD=180^\circ.
\]
Substituting the contact arcs gives
\[
g_4=g_1+g_3. \tag{1}
\]

### 2. Inversion in the incircle

Invert about the incircle. We use the standard tangent fact: if the tangents at two points \(P,Q\) of a circle centered at \(I\) meet at \(X\), then the inverse of \(X\) is the midpoint of the chord \(PQ\). Indeed, in right triangle \(IPX\), the foot \(H\) of the altitude from \(P\) to \(IX\) satisfies \(IH\cdot IX=IP^2\), so \(H\) is the inverse of \(X\); the same foot is the midpoint of the chord of contact \(PQ\).

Let
\[
M_1,M_2,M_3,M_4,M_5
\]
be the midpoints of
\[
T_6T_1,\ T_1T_2,\ T_2T_3,\ T_3T_4,\ T_4T_5,
\]
respectively. Thus the inverses of \(A,B,C,D,E\) are \(M_1,M_2,M_3,M_4,M_5\). Since \(A,B,C,D,E\) are concyclic, inversion gives
\[
M_1,M_2,M_3,M_4,M_5\ \text{are concyclic}. \tag{2}
\]
(Here and below \(M4\) is a typo-free rendering of \(M_4\) in the final version.)

Let \(S=BC\cap DE\), and let \(N\) be the midpoint of \(T_2T_4\). Since \(S\) is the intersection of the tangents at \(T_2\) and \(T_4\), its inverse is \(N\).

### 3. A midpoint collinearity in the contact hexagon

In the notation of vectors, or simply by the midpoint theorem,
\[
M_1M_2\parallel T_6T_2,\qquad
M_2M_3\parallel T_1T_3,\qquad
M_3M_4\parallel T_2T_4. \tag{3}
\]
Indeed, for example
\[
\overrightarrow{M_1M_2}
=\frac{\overrightarrow{T_2}-\overrightarrow{T_6}}2.
\]

Because \(M_1,M_2,M_3,M_4\) are concyclic,
\[
\angle(M_4M_1,M_4M_3)
=\angle(M_2M_1,M_2M_3).
\]
Using (3), this becomes
\[
\angle(M_4M_1,M_4M_3)=\angle(T_6T_2,T_1T_3). \tag{4}
\]
The chords \(T_6T_2\) and \(T_1T_3\) intersect inside the contact circle, so the intersecting-chords angle theorem gives
\[
2\angle(T_6T_2,T_1T_3)=\widehat{T_6T_1}+\widehat{T_2T_3}=g_1+g_3.
\]
By (1) this is \(g_4\). On the other hand, the inscribed angle \(\angle T_3T_2T_4\) subtends the arc \(T_3T_4\), so
\[
2\angle T_3T_2T_4=g_4.
\]
Therefore
\[
\angle(M_4M_1,M_4M_3)=\angle T_3T_2T_4.
\]
Since \(M_3M_4\parallel T_2T_4\), this forces
\[
M_1M_4\parallel T_2T_3. \tag{5}
\]

Now \(M_3,M_4,N\) are the midpoints of the sides of triangle \(T_2T_3T_4\). Hence
\[
M_4N\parallel T_2T_3. \tag{6}
\]
From (5) and (6), the lines \(M_1M_4\) and \(M_4N\) coincide; consequently
\[
M_1,M_4,N\ \text{are collinear}. \tag{7}
\]

Inverting back, the collinearity (7) says that
\[
A,D,S,I\ \text{are concyclic}. \tag{8}
\]

### 4. The line \(AS\) bisects \(\angle BAD\)

Put
\[
\alpha=\angle FAB,\qquad \theta=\angle CDE=\angle DAF.
\]
Because \(AI\) and \(DI\) are internal angle bisectors of the tangential hexagon,
\[
\angle BAI=\frac\alpha2,\qquad \angle EDI=\frac\theta2.
\]
The points \(S,D,E\) are collinear. In the convex configuration \(DS\) is the extension of \(DE\), so
\[
\angle SDI=180^\circ-\frac\theta2.
\]
Since \(A,D,S,I\) are concyclic, opposite angles give
\[
\angle SAI=180^\circ-\angle SDI=\frac\theta2.
\]
Moreover \(\alpha=\angle FAD+\angle DAB=\theta+\angle BAD\). Therefore
\[
\angle BAS=\angle BAI-\angle SAI
=\frac\alpha2-\frac\theta2
=\frac{\alpha-\theta}{2}
=\frac{\angle BAD}{2}.
\]
Thus \(AS\) is the internal bisector of \(\angle BAD\). (The same computation in directed angles covers the other convex ordering; limiting handles the parallel case \(BC\parallel DE\).)

### 5. From the angle bisector to the product

Let \(J\) be the second intersection of \(AS\) with the circumcircle \(\Gamma\) of \(ABCDE\). Since \(AS\) bisects \(\angle BAD\), the point \(J\) is the midpoint of an arc \(BD\), and in particular
\[
JB=JD. \tag{9}
\]

Because \(S\) lies on the secants \(SCB\) and \(SDE\) to \(\Gamma\),
\[
SB\cdot SC=SD\cdot SE.
\]
Invert about \(S\) with this common power. The inversion preserves \(\Gamma\), swaps \(B\leftrightarrow C\), swaps \(D\leftrightarrow E\), and swaps the two intersections \(A\leftrightarrow J\) of the secant \(SAJ\).

For two points \(X,Y\) on \(\Gamma\), with images \(X',Y'\) under this inversion,
\[
XY=\frac{SX\cdot SY}{k}\,X'Y',
\]
where \(k=SB\cdot SC=SD\cdot SE\). Applying this to \(JB\) and \(JD\), whose endpoint images are respectively \(A,C\) and \(A,E\), gives
\[
JB=\frac{SJ\cdot SB}{k}\,AC,\qquad
JD=\frac{SJ\cdot SD}{k}\,AE.
\]
By (9),
\[
SB\cdot AC=SD\cdot AE,
\]
or
\[
\frac{AC}{AE}=\frac{SD}{SB}. \tag{10}
\]

Finally, in the cyclic quadrilateral \(BCDE\),
\[
\triangle SBE\sim\triangle SDC
\]
because \(\angle SBE=\angle EDC\) and \(\angle SEB=\angle BCD\). Hence
\[
\frac{SD}{SB}=\frac{CD}{BE}. \tag{11}
\]
Combining (10) and (11),
\[
\frac{AC}{AE}=\frac{CD}{BE},
\]
so
\[
AC\cdot BE=AE\cdot CD.
\]

## Status

Draft for triage. The inversion/midpoint portions need a careful directed-angle and degenerate-case review before this is treated as final.
