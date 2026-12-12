# Verified comparison of marked hyperbolic knot exteriors

On the 55 pairs in `../data/combined.json`, verified geometry decided every pair. It recognized the same oriented knot in all 22 positive pairs and distinguished all 33 pairs with equal Alexander and Jones polynomials. A fresh verification of both exteriors and an exhaustive symmetry check agreed with every result. Both the 30-second and the one-second per-pair limits produced all 55 decisions. The benchmark inputs have canonical retriangulations with 4–26 tetrahedra.

| Per-pair limit | Phase | Pairs | Median wall time | Maximum wall time | Sum of pair wall times |
|---|---|---:|---:|---:|---:|
| 30 s | Discovery | 55 | 0.215 s | 0.475 s | 13.211 s |
| 30 s | Replay | 55 | 0.187 s | 0.491 s | 13.130 s |
| 1 s | Discovery | 55 | 0.190 s | 0.562 s | 13.335 s |
| 1 s | Replay | 55 | 0.205 s | 0.562 s | 14.230 s |

## What the decision certifies

1. Validate the braid and count components from its permutation. Construct the oriented braid-closure diagram directly using Spherogram. The number of strands inferred by its public constructor must match the input. Its directed crossings feed SnapPy's link-complement triangulation, which chooses the meridian by the right-hand rule and the homologically trivial longitude pointing along the knot. See the [Spherogram constructor](https://github.com/3-manifolds/Spherogram/blob/d4b7dbb0c65dfa6f3ccc9a1ba76afaad14d0f04c/spherogram_src/links/links_base.py#L813-L855) and the SnapPy kernel's [meridian](https://github.com/3-manifolds/SnapPy/blob/f8582d0a370ccbdfad66741594bc5f35e293981f/src/snappy/extensions/SnapPy/kernel/kernel_code/link_complement.c#L1312-L1316) and [longitude conventions](https://github.com/3-manifolds/SnapPy/blob/f8582d0a370ccbdfad66741594bc5f35e293981f/src/snappy/extensions/SnapPy/kernel/kernel_code/link_complement.c#L1449-L1454).
2. Call `canonical_retriangulation(verified=True)` on each complete one-cusped exterior. This verifies the hyperbolic canonical decomposition using Sage interval or exact arithmetic inside SnapPy. Compute the combinatorial isomorphism signature with the ambient orientation, cusp and two **directed** peripheral curves retained. The readily available `isometry_signature(of_link=True)` treats these curves as unoriented, which loses information on inverses of knots. See [verified canonical retriangulation](https://snappy.computop.org/verify_canon.html), [isometry signatures](https://snappy.computop.org/manifold.html#snappy.Manifold.isometry_signature), and [decorated triangulation signatures](https://snappy.computop.org/triangulation.html#snappy.Triangulation.triangulation_isosig).
3. Compare both signed signatures. The canonical decomposition is intrinsic to the hyperbolic exterior. Rigidity turns topological equivalence into isometric equivalence. A meridian-preserving homeomorphism extends across the knot's solid torus. With the ambient orientation and longitude direction preserved, the extension identifies the oriented knots in the oriented sphere. Distinct signed signatures distinguish the marked exteriors. This is an application of established hyperbolic topology and the existing verified SnapPy algorithm. See [Goerner’s verification paper](https://nyjm.albany.edu/j/2017/23-24v.pdf) and [the peripheral extension criterion](https://www.mdpi.com/2073-8994/4/1/129).

Every certificate records both literal input braids' joint SHA-256 digest, case ID, algorithm identifier, two marked signatures and verdict. Replay reconstructs each marked exterior under a different triangulation seed, rechecks its canonical decomposition, compares the recomputed record with the saved one, and enumerates all isomorphisms between the two canonical triangulations. The two columns of each recorded cusp matrix give the meridian and longitude images. For a single oriented cusp the identity matrix preserves both directed curves and has positive boundary determinant, hence preserves ambient orientation. An equivalent pair must admit the identity cusp matrix. An inequivalent pair must admit none. Several geometric maps can have the same matrix.

Replay uses the same SnapPy/Sage implementation for the geometric proof and an additional combinatorial decision check. The saved signature strings alone cannot certify that a given input has the asserted geometry. Precision failures, process timeouts, inadmissible inputs, or unsuccessful geometric verification yield `unknown`. That status makes no claim about equivalence or hyperbolicity. Replay rejects altered metadata, altered signatures, changed inputs and missing certificates for inputs it can decide.

## Reproducing the measurements

From the project root on Linux with conda-forge available, create the pinned environment and run the two phases in separate interpreter invocations. Every case runs in a fresh forked child after the parent has imported SnapPy. The default per-pair watchdog is 30 seconds. Its budget starts after launching the child and includes construction of both exteriors. The published wall times also include worker launch, IPC and cleanup. Pending workers are killed after the fixed join grace period. Run the commands with `--timeout 1 --outdir /tmp/knot-geometry-one-second` to reproduce the paired one-second experiment.

```bash
micromamba env create -f hyper/environment.yml
micromamba activate knot-geometry
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python hyper/compare.py discover --cases data/combined.json --outdir /tmp/knot-geometry
python hyper/compare.py replay --cases data/combined.json --outdir /tmp/knot-geometry
python hyper/compare.py discover --cases hyper/controls.json --outdir /tmp/knot-orientation --timeout 10
python hyper/compare.py replay --cases hyper/controls.json --outdir /tmp/knot-orientation --timeout 10
python hyper/test_compare.py
```

The runs used Linux x86-64, Python 3.12.16, SageMath 10.10, SnapPy 3.3.2, Spherogram 2.4.1 and SciPy 1.18.1. The conda transaction reported 625 MB of downloads and took approximately 137 seconds from creation of its log to transaction completion. Installing SnapPy with a warm pip cache took about 3 seconds and adding SciPy took about 10 seconds. These setup measurements exclude bootstrap, exploratory installations and intervening diagnostics. The measured SnapPy import took 1.1–1.3 seconds per phase and is outside the per-case measurements. The first side of each case also pays the cost of loading any verifier modules that SnapPy imports lazily. Some primary discovery timings overlapped the separate controls run. Only the 55 declared pairs, under these limits, are covered by the performance measurements.

## Orientation and failure controls

| Input | Expected result | Replay observation |
|---|---|---|
| Chiral 5_2 and mirror | Inequivalent | Every isomorphism has boundary determinant −1 |
| Noninvertible 8_17 and reverse | Inequivalent | The only matrices are diag(−1,−1) and diag(−1,1) |
| Invertible 5_2 and reverse | Equivalent | An identity cusp action exists |
| Figure-eight and mirror | Equivalent | An identity cusp action exists |
| Empty one-strand closure | Unknown | Unknot recognized as outside this branch |
| Two-strand closure with two crossings | Unknown | Multiple components detected |
| Trefoil versus figure-eight | Unknown | Canonical hyperbolic verification for trefoil failed |

The control braids come from Spherogram's `Link(name).braid_word()`. The mirror negates all generator signs. To obtain the reversed oriented closure, read the signed generators in reverse order. This is obtained by turning the braid through a half-turn in three-space and orienting its strands downwards again. The (8_{17}) example directly tests the case in which preserving the ambient orientation alone would identify the underlying knot with its reverse. See [the symmetry type of 8_17](https://katlas.org/wiki/8_17).

`discovery.jsonl`, `replay.jsonl` and `certificates.jsonl` hold the 30-second run. `one_second/` holds the matched run and `controls_results/` holds the separate controls. Each results directory contains both phase summaries. Layout and CPU scheduling can affect timings between runs. Census names and expected labels are consulted only when scoring results.
