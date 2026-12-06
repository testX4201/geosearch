// MIX-1 configuration figure — cyclic quad + curvilinear incircles + 6-point circle
// Compile: asy -f pdf mix1.asy
size(11cm);
// Example configuration (numeric instance, angles in radians on unit circle):
// A,B,C,D cyclic; P=AC∩BD; E=AB∩CD; F=AD∩BC
pair A=dir(40), B=dir(130), C=dir(200), D=dir(310);
path Omega=unitcircle;
pair P=extension(A,C,B,D);
pair E=extension(A,B,C,D);
pair F=extension(A,D,B,C);
draw(Omega, black+1.1);
draw(A--B--C--D--cycle, black+1.0);
draw(A--C, blue+0.7+dashed);
draw(B--D, blue+0.7+dashed);
draw(E--A, gray+0.6);
draw(E--C, gray+0.6);
// NOTE: curvilinear incircles, incenters, touchpoints, tangency points X1,X2,T1,T2,
// and the six-point circle are computed numerically — see mkfig.py for exact instance.
// This .asy is the style template; final coordinates will be injected once the
// statement is locked.
dot(A);dot(B);dot(C);dot(D);
label("$A$",A,NE);label("$B$",B,NW);label("$C$",C,SW);label("$D$",D,SE);
label("$\Omega$",dir(80),N);
