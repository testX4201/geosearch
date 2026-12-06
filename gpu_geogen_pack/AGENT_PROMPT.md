# Task: GPU-accelerated olympiad geometry theorem search

You are searching for novel, competition-quality geometry theorems about QUADRILATERALS (cyclic especially) at ISL G5-G8 difficulty, using a GPU batch engine. The attached `gpu_geogen_pack.tar.gz` contains a working torch/CUDA pipeline. Extract it and read README.md first.

## Setup
1. Verify GPU: `nvidia-smi` — any CUDA GPU works (developed on T4).
2. Install torch CUDA build: `pip install torch --index-url https://download.pytorch.org/whl/cu121` (use cu118/cu124 matching the driver).
3. Extract: `tar xzf gpu_geogen_pack.tar.gz`.

## What to run
- `python3 scan_fast.py 4096` — the main engine: exhaustive depth-1 construction closure over cyclic quadrilaterals, aligned-index vectorized predicate scan. Results in `/tmp/gpu_enum_hits.pkl`. Then verify hits in fp64 before trusting them (fp32 scan noise is real).
- `python3 gpu_geogen2.py 10 cyclic` then `python3 gpu_verify.py` then `python3 gpu_decode.py` — the random-program engine with fp64 replay verification; outputs readable construction narratives in `/tmp/gpu_decoded.txt`.

## Critical lessons baked into the design (do not skip)
1. fp16 is too unstable for chained geometric constructions — use fp32 on GPU, fp64 CPU replay for verification.
2. Random deep construction programs hit theorems at ~1/24k configs at ANY depth — the bottleneck is construction coherence, not depth or speed. Exhaustive enumeration of shallow depth is far more productive than random deep sampling.
3. Degenerate constructions dominate raw hits: self-intersections, reflections of points lying on the mirror line, centers of degenerate triangles. The validity-propagation filters in the code are load-bearing — do not remove them.
4. Trivial-looking exact hits are usually artifacts: check for coincidence collapses, right-angle diameter circles, angle-bisector trivialities (vertical angles!), pole-polar degeneracies, and anticenter/Brokard/Japanese-theorem rediscoveries before getting excited.
5. Concyclicity of points on the SAME given circle is trivially degenerate — exclude.

## The goal
Find a theorem that is (a) exact in fp64 across many random configurations, (b) fails for non-cyclic quads if the setting is cyclic, (c) NOT a known result — check against IMO/ISL canon, and (d) elegant: few constructed points, no jargon (no "symmedian point" in the statement), symmetric. Known-rediscovery examples to calibrate against: the tangent-at-E-to-circle-through-diagonal-midpoints-passing-through-Z theorem is an actual IMOSL problem — hits of that difficulty are the target, but they must be unpublished.

## Optional: CPU GeoGen (the reference implementation)
PatrikBak/GeoGen (github) builds with .NET 10 (`dotnet build -c Release` in Source/). Run with `DOTNET_ROOT` set if dotnet is user-installed. It reads input files from Examples/Inputs — `CyclicQuadrilateral` is a supported initial configuration. Its theorem prover auto-excludes easy theorems but MISSES angle-bisector trivialities — survival is weak evidence of difficulty.
