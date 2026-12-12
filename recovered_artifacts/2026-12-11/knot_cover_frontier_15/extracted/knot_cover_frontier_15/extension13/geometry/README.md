# Verified resolution of the three independent-diagram gaps

The directed Vogel braids for 11a₃₁₁, 11a₂₃₀ and 12a₂₇₉ each represent the oriented table knot with the **direct** generator signs. Negating all crossing signs gave an inequivalent oriented knot in all three cases. These six inputs come from the previous independent-diagram test through twelve crossings. They constitute a targeted follow-up to that test.

| Knot | Canonical tetrahedra per exterior | Identity cusp maps / all maps, direct | Identity cusp maps / all maps, signs negated |
|---|---:|---:|---:|
| 11a₃₁₁ | 16 | 2/4 | 0/4 |
| 11a₂₃₀ | 16 | 2/4 | 0/4 |
| 12a₂₇₉ | 22 | 1/2 | 0/2 |

The comparator constructs both marked exteriors from their literal braid inputs and calls `canonical_retriangulation(verified=True)` under Sage. It compares their decorated isomorphism signatures, retaining ambient orientation and both directed peripheral curves. Replay starts a fresh process with a different triangulation seed, repeats both verified geometric computations and enumerates every combinatorial isomorphism of the resulting canonical triangulations. An identity cusp matrix preserves the oriented meridian and preferred longitude, and the meridian-preserving map extends over the knot’s solid torus. Every matrix on the opposite-sign comparisons had determinant −1. The replay records all matrices, including multiplicities. [SnapPy canonical retriangulation](https://www.math.uic.edu/t3m/SnapPy/verify_canon.html) · [Oriented peripheral decorations](https://snappy.computop.org/triangulation.html#snappy.Triangulation.triangulation_isosig)

`build.py` extracts the six inputs using the earlier list of missed names, without consulting any geometric output. `cases.json` includes both endpoints for each case. `certificates.jsonl`, `discovery.jsonl` and `replay.jsonl` are the geometric evidence from the five-second-per-phase run. Discovery took 2.13 seconds in aggregate and replay took 1.41 seconds. SnapPy import times of 1.81 and 1.03 seconds were measured separately. `one_second/` repeats both phases with a one-second limit on each. `shared_second.json` records a third execution with a single one-second limit for discovery **and** fresh replay per pair after package loading. All six finished in 0.343–0.648 seconds each on that run.

To reuse this optional fallback for an arbitrary braid pair in the Sage/SnapPy environment, call `extension13.geometry.fallback.prepare()` once and then `resolve(pair, seconds=1.0)`. A successful output includes a certificate, signed decision and cusp matrices. `replay(pair, certificate, seconds=1.0)` checks the binding and reruns the verifier. Nonhyperbolic inputs, failed verification and exhausted time budgets can yield `unknown`. The local geometric implementation is `forward/hyper/compare.py`. Its public comparison and verification routines use no knot-polynomial evaluations.

Tested on Linux, Python 3.12.16, SageMath 10.10, SnapPy 3.3.2 and Spherogram 2.4.1. Install `forward/hyper/environment.yml` and activate the resulting environment so Sage’s companion executables are on `PATH`. From the extracted project root:

```sh
python extension13/geometry/build.py
python forward/hyper/compare.py discover --cases extension13/geometry/cases.json --outdir /tmp/marked-geometry --timeout 1
python forward/hyper/compare.py replay --cases extension13/geometry/cases.json --outdir /tmp/marked-geometry --timeout 1
python extension13/geometry/fallback.py pair.json --seconds 5
```
