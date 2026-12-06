# deep/it4+incenter triage — 114 verified

### rank 4245: ConcyclicPoints: C, D, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = IntersectionOfLinesFromPoints(E, G, F, H)
```

### rank 4235: CollinearPoints: E, G, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = SecondIntersectionOfCircleAndLineFromPoints(H, F, C, D)
```

### rank 4181: ConcurrentLines: [C, E], [D, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Circumcenter(A, B, G)
J = Circumcenter(A, B, F)
```

### rank 4172: ConcurrentLines: [B, H], [C, G], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Circumcenter(A, E, F)
J = Circumcenter(D, E, F)
```

### rank 4168: ConcyclicPoints: E, H, I, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Incenter(E, G, H)
J = Incenter(E, F, H)
```

### rank 4168: ConcyclicPoints: F, G, I, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Incenter(E, G, H)
J = Incenter(E, F, H)
```

### rank 4163: ConcyclicPoints: E, F, I, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, G, H)
J = IntersectionOfLinesFromPoints(D, F, G, H)
```

### rank 4154: ConcurrentLines: [A, C], [B, D], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = IntersectionOfLinesFromPoints(C, G, D, F)
```

### rank 4122: ConcurrentLines: [A, G], [B, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Midpoint(E, H)
J = Midpoint(F, G)
```

### rank 4121: ConcurrentLines: [C, H], [D, E], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, F, B, G)
J = Orthocenter(E, H, I)
```

### rank 4082: ConcyclicPoints: B, C, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(E, F)
I = SecondIntersectionOfCircleAndLineFromPoints(H, G, A, D)
```

### rank 2018: ConcyclicPoints: E, F, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = SecondIntersectionOfCircleAndLineFromPoints(E, G, A, B)
```

### rank 2018: ConcyclicPoints: A, B, E, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = SecondIntersectionOfCircleAndLineFromPoints(E, G, F, H)
```

### rank 1993: ConcurrentLines: [B, H], [D, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, C, D)
J = IntersectionOfLinesFromPoints(A, E, C, G)
```

### rank 1978: ConcurrentLines: [A, I], [D, H], [E, F]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = OppositePointOnCircumcircle(A, B, C)
I = ReflectionInLineFromPoints(A, G, H)
```

### rank 1978: ConcurrentLines: [D, H], [E, F], [G, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = OppositePointOnCircumcircle(A, B, C)
I = ReflectionInLineFromPoints(G, A, H)
```

### rank 1961: ConcurrentLines: [B, C], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 1961: ConcurrentLines: [A, D], [B, I], [C, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 1961: ConcurrentLines: [B, I], [C, H], [D, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 1961: ConcurrentLines: [A, G], [B, I], [C, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 1961: ConcurrentLines: [B, I], [C, H], [E, F]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(C, D, E, G)
```

### rank 1961: ConcurrentLines: [A, I], [C, H], [F, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(C, D, E, G)
```

### rank 1961: ConcurrentLines: [B, I], [D, H], [F, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(C, D, E, G)
```

### rank 1961: ConcurrentLines: [A, C], [F, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(C, G, E, F)
```

### rank 1961: ConcurrentLines: [A, I], [B, D], [C, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(C, G, E, F)
```

### rank 1961: ConcurrentLines: [A, I], [C, H], [D, E]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(C, G, E, F)
```

### rank 1961: ConcurrentLines: [A, I], [B, E], [C, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(C, G, E, F)
```

### rank 1950: ConcyclicPoints: A, E, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(F, E, A, D)
I = SecondIntersectionOfCircleAndLineFromPoints(G, E, A, B)
```

### rank 1948: ConcurrentLines: [A, E], [D, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Circumcenter(A, E, F)
J = Circumcenter(E, G, H)
```

### rank 1946: ConcyclicPoints: F, G, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, B, E, G)
I = SecondIntersectionOfCircleAndLineFromPoints(C, D, E, G)
```

### rank 1945: ConcurrentLines: [B, C], [E, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, E, H)
J = IntersectionOfLinesFromPoints(C, D, F, G)
```

### rank 1945: ConcurrentLines: [A, D], [G, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, E, H)
J = IntersectionOfLinesFromPoints(C, D, F, G)
```

### rank 1945: ConcurrentLines: [A, J], [B, I], [C, D]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = ReflectionInLineFromPoints(A, E, F)
J = ReflectionInLineFromPoints(B, G, H)
```

### rank 1943: ConcyclicPoints: G, H, I, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, F, H)
J = IntersectionOfLinesFromPoints(D, F, E, G)
```

### rank 1942: ConcyclicPoints: A, D, E, H
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, E, G)
```

### rank 1942: ConcyclicPoints: B, C, E, H
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, E, G)
```

### rank 1942: ConcyclicPoints: A, C, G, H
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, E, G)
```

### rank 1942: ConcyclicPoints: B, D, G, H
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, E, G)
```

### rank 1934: ConcyclicPoints: A, C, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = SecondIntersectionOfCircleAndLineFromPoints(C, G, D, E)
```

### rank 1934: ConcyclicPoints: B, D, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = SecondIntersectionOfCircleAndLineFromPoints(C, G, D, E)
```

### rank 1931: ConcurrentLines: [C, J], [D, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = PerpendicularProjectionOnLineFromPoints(A, E, F)
J = PerpendicularProjectionOnLineFromPoints(B, G, H)
```

### rank 1924: CollinearPoints: E, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = SecondIntersectionOfCircleAndLineFromPoints(C, G, D, E)
```

### rank 1908: CollinearPoints: B, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, E, G)
I = ReflectionInLineFromPoints(A, E, G)
```

### rank 1898: ConcurrentLines: [C, G], [D, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = Orthocenter(F, G, I)
```

### rank 1893: ConcurrentLines: [A, J], [C, E], [D, H]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, F, G)
J = Circumcenter(A, G, I)
```

### rank 1890: ConcurrentLines: [A, G], [C, D], [F, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, F, E, H)
J = ReflectionInLineFromPoints(I, F, G)
```

### rank 1883: ConcurrentLines: [B, C], [D, F], [E, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = ReflectionInLineFromPoints(E, G, H)
J = ReflectionInLineFromPoints(D, E, I)
```

### rank 1883: ConcurrentLines: [B, C], [D, J], [E, F]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = ReflectionInLineFromPoints(E, G, H)
J = ReflectionInLineFromPoints(A, E, I)
```

### rank 1864: ConcurrentLines: [A, H], [D, I], [E, F]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = OppositePointOnCircumcircle(A, B, C)
I = SecondIntersectionOfCircleAndLineFromPoints(H, G, B, C)
```

### rank 1859: ConcyclicPoints: B, C, E, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, G, H)
J = ReflectionInLineFromPoints(F, E, I)
```

### rank 1859: ConcyclicPoints: B, C, F, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, G, H)
J = ReflectionInLineFromPoints(F, E, I)
```

### rank 1858: ConcyclicPoints: A, D, H, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, E, F)
I = SecondIntersectionOfCircleAndLineFromPoints(H, G, B, C)
```

### rank 1855: ConcyclicPoints: A, B, C, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, G, H)
J = IntersectionOfLinesFromPoints(A, I, D, F)
```

### rank 1855: ConcyclicPoints: B, C, D, J
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, G, H)
J = IntersectionOfLinesFromPoints(A, I, D, F)
```

### rank 1854: ConcyclicPoints: B, E, G, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, E, G)
I = ReflectionInLineFromPoints(H, E, G)
```

### rank 1833: ConcyclicPoints: A, C, D, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = ReflectionInLineFromPoints(A, F, H)
```

### rank 1833: ConcyclicPoints: B, C, D, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = ReflectionInLineFromPoints(A, F, H)
```

### rank 1830: ConcyclicPoints: B, D, G, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(F, A, C)
I = SecondIntersectionOfCircleAndLineFromPoints(H, G, E, F)
```

### rank 1830: ConcyclicPoints: C, D, E, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(E, F)
I = PerpendicularProjectionOnLineFromPoints(G, F, H)
```

### rank 1830: ConcyclicPoints: A, C, F, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(E, F)
I = PerpendicularProjectionOnLineFromPoints(G, F, H)
```

### rank 1830: ConcyclicPoints: B, D, F, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(E, F)
I = PerpendicularProjectionOnLineFromPoints(G, F, H)
```

### rank 1827: ConcyclicPoints: A, D, E, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = IntersectionOfLinesFromPoints(E, G, F, H)
```

### rank 1827: ConcyclicPoints: B, C, E, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = IntersectionOfLinesFromPoints(E, G, F, H)
```

### rank 1827: ConcyclicPoints: A, C, G, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = IntersectionOfLinesFromPoints(E, G, F, H)
```

### rank 1823: ConcurrentLines: [B, I], [E, G], [F, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(F, E, G)
I = ReflectionInLineFromPoints(A, F, H)
```

### rank 1817: ConcyclicPoints: A, D, F, I
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(F, E, A, D)
I = SecondIntersectionOfCircleAndLineFromPoints(H, G, B, C)
```

### rank 915: ConcurrentLines: [B, I], [C, D], [G, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = IntersectionOfLinesFromPoints(C, H, E, F)
```

### rank 915: ConcurrentLines: [B, I], [D, F], [G, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = IntersectionOfLinesFromPoints(C, H, E, F)
```

### rank 915: ConcurrentLines: [B, I], [C, F], [G, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = Midpoint(A, B)
I = IntersectionOfLinesFromPoints(C, H, E, F)
```

### rank 910: ConcurrentLines: [A, D], [B, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(D, H, F, G)
```

### rank 910: ConcurrentLines: [B, I], [D, G], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(D, H, F, G)
```

### rank 910: ConcurrentLines: [A, G], [B, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(D, H, F, G)
```

### rank 909: ConcurrentLines: [C, I], [D, H], [E, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(A, D, F, H)
```

### rank 909: ConcurrentLines: [A, H], [B, I], [E, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(A, D, F, H)
```

### rank 903: ConcurrentLines: [A, B], [E, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, A, H)
```

### rank 903: ConcurrentLines: [B, F], [E, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, A, H)
```

### rank 903: ConcurrentLines: [A, F], [E, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, A, H)
```

### rank 898: ConcurrentLines: [A, D], [C, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(A, H, F, G)
```

### rank 898: ConcurrentLines: [C, I], [D, G], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(A, H, F, G)
```

### rank 898: ConcurrentLines: [A, G], [C, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, B, C)
I = IntersectionOfLinesFromPoints(A, H, F, G)
```

### rank 891: ConcurrentLines: [B, C], [D, H], [E, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, B, G)
```

### rank 891: ConcurrentLines: [C, G], [D, H], [E, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, B, G)
```

### rank 891: ConcurrentLines: [B, G], [D, H], [E, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(A, B, C)
I = ReflectionInLineFromPoints(F, B, G)
```

### rank 867: ConcurrentLines: [A, I], [B, H], [E, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = OppositePointOnCircumcircle(A, B, C)
I = ReflectionInLineFromPoints(A, F, H)
```

### rank 867: ConcurrentLines: [B, H], [E, G], [F, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = OppositePointOnCircumcircle(A, B, C)
I = ReflectionInLineFromPoints(F, A, H)
```

### rank 852: ConcurrentLines: [D, I], [E, H], [F, G]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, B, D, E)
I = OppositePointOnCircumcircle(B, A, C)
```

### rank 850: ConcurrentLines: [C, G], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 850: ConcurrentLines: [B, G], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, B, E, G)
I = IntersectionOfLinesFromPoints(A, C, F, G)
```

### rank 850: ConcurrentLines: [C, E], [F, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(B, C, E, F)
```

### rank 850: ConcurrentLines: [A, E], [F, G], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = IntersectionOfLinesFromPoints(A, F, E, G)
I = IntersectionOfLinesFromPoints(B, C, E, F)
```

### rank 849: ConcurrentLines: [B, F], [G, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, C, E)
J = IntersectionOfLinesFromPoints(A, F, E, G)
```

### rank 847: ConcurrentLines: [B, F], [E, J], [G, I]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = Circumcenter(C, E, H)
```

### rank 847: ConcurrentLines: [B, E], [F, G], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, F, H)
J = Circumcenter(A, E, F)
```

### rank 846: ConcurrentLines: [A, J], [D, H], [F, I]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = Orthocenter(A, G, H)
```

### rank 845: ConcurrentLines: [B, H], [F, G], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, F)
J = Circumcenter(D, E, F)
```

### rank 844: ConcurrentLines: [A, I], [D, F], [G, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Orthocenter(A, E, H)
J = PerpendicularProjectionOnLineFromPoints(G, C, F)
```

### rank 841: ConcurrentLines: [B, H], [E, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, C, E)
J = ReflectionInLineFromPoints(C, F, G)
```

### rank 841: ConcurrentLines: [B, C], [D, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = ReflectionInLineFromPoints(G, B, D)
```

### rank 841: ConcurrentLines: [C, G], [D, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = ReflectionInLineFromPoints(G, B, D)
```

### rank 841: ConcurrentLines: [B, G], [D, I], [E, H]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = SecondIntersectionOfCircleAndLineFromPoints(A, F, D, E)
I = ReflectionInLineFromPoints(G, B, D)
```

### rank 841: ConcurrentLines: [A, D], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, C, F)
I = ReflectionInLineFromPoints(G, C, D)
```

### rank 841: ConcurrentLines: [D, G], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, C, F)
I = ReflectionInLineFromPoints(G, C, D)
```

### rank 841: ConcurrentLines: [A, G], [E, F], [H, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = PerpendicularProjectionOnLineFromPoints(A, C, F)
I = ReflectionInLineFromPoints(G, C, D)
```

### rank 840: ConcurrentLines: [B, D], [C, E], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = ReflectionInLineFromPoints(C, F, G)
```

### rank 840: ConcurrentLines: [B, H], [C, J], [E, I]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Orthocenter(A, E, H)
J = Orthocenter(C, F, G)
```

### rank 839: ConcurrentLines: [E, G], [F, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, F)
J = PerpendicularProjectionOnLineFromPoints(A, F, G)
```

### rank 839: ConcurrentLines: [B, F], [C, E], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, B, H)
J = PerpendicularProjectionOnLineFromPoints(C, F, G)
```

### rank 839: ConcurrentLines: [B, F], [E, G], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, F, H)
J = PerpendicularProjectionOnLineFromPoints(A, G, H)
```

### rank 839: ConcurrentLines: [D, H], [E, G], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, E, F, H)
J = PerpendicularProjectionOnLineFromPoints(D, F, G)
```

### rank 834: ConcurrentLines: [B, D], [G, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = IntersectionOfLinesFromPoints(A, B, E, H)
J = IntersectionOfLinesFromPoints(A, C, E, F)
```

### rank 833: ConcurrentLines: [A, G], [D, F], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Circumcenter(E, G, H)
J = PerpendicularProjectionOnLineFromPoints(A, E, F)
```

### rank 833: ConcurrentLines: [A, G], [B, H], [I, J]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = Circumcenter(E, G, H)
J = PerpendicularProjectionOnLineFromPoints(B, F, G)
```

### rank 833: ConcurrentLines: [A, G], [D, J], [E, I]
```
CyclicQuadrilateral: A, B, C, D
E = Incenter(A, B, C)
F = Incenter(B, C, D)
G = Incenter(A, C, D)
H = Incenter(A, B, D)
I = ReflectionInLineFromPoints(A, E, H)
J = ReflectionInLineFromPoints(B, E, F)
```

### rank 831: ConcurrentLines: [B, H], [C, D], [G, I]
```
CyclicQuadrilateral: A, B, C, D
E = IntersectionOfLinesFromPoints(A, C, B, D)
F = IntersectionOfLinesFromPoints(A, B, C, D)
G = IntersectionOfLinesFromPoints(A, D, B, C)
H = ReflectionInLineFromPoints(A, C, F)
I = ReflectionInLineFromPoints(E, C, D)
```
