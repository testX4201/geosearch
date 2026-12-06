# GPU-GeoGen build (torch/CUDA)

Requires: python3 + torch cu121 (`pip install torch --index-url https://download.pytorch.org/whl/cu121`), NVIDIA GPU.

## Files
- `gpu_geogen2.py` — batched random-program construction engine (v2): random deep construction programs over cyclic/general quadrilaterals, validity-propagated degeneracy filtering, predicate scan (collinear/concyclic) in fp32. Usage: `python3 gpu_geogen2.py <nseeds> <cyclic|general>` — each seed = 8192 configs, saves hits to /tmp/gpu_hits2.pt.
- `gpu_verify.py` — fp64 CPU replay verification of scan hits (exactness filter). Reads /tmp/gpu_hits2.pt, writes /tmp/gpu_survivors.pt.
- `gpu_decode.py` — decodes survivors into human-readable construction narratives in /tmp/gpu_decoded.txt.
- `gpu_enum.py` — depth-1 exhaustive construction closure builders (kernel library: intersections, centers, projections, reflections, circle ops).
- `scan_fast.py` — exhaustive aligned-index scan: batch of cyclic quads, ~110 depth-1 objects aligned across batch, tests every collinear-triple/concyclic-quadruple index pattern across ALL configs at once; hit must hold in >=90% of configs. Usage: `python3 scan_fast.py <batchsize>`. Output /tmp/gpu_enum_hits.pkl.

## Design notes (important)
- Aligned-index inversion: exhaustive enumeration gives object indices the same meaning across the batch, so predicate evidence accumulates across thousands of configs in one vectorized pass — noise can't fake 90% share.
- Random program sampling (gpu_geogen2) hits only ~1/24k configs regardless of depth: construction coherence, not depth, is the bottleneck. Exhaustive enumeration (scan_fast) is the productive path.
- All fp32 GPU hits MUST be fp64-replay-verified before use; fp16 is too unstable for chained intersections.
- Triviality filtering is heuristic (ancestor bitsets, degeneracy propagation); GeoGen's prover misses angle-bisector trivialities too — final difficulty judgment is manual.
