# Certified comparison of oriented knot closures

The new external benchmark has 55 distinct input pairs. The previous solver certified 23, the updated braid solver certified 24, and verified comparison of hyperbolic exteriors certified all 55. Every credited answer passed replay. The measurements apply to the supplied presentations and resource budgets. All 55 pairs have hyperbolic exteriors. See the routing experiment in `cascade/` for an end-to-end comparison of two possible orders.

| Pair selection | Pairs | Previous | With braid normal forms | Verified geometry |
|---|---:|---:|---:|---:|
| Named knot, published braid versus a braid derived from a separate Rolfsen diagram | 10 | 2 | 2 | 10 |
| Named knot, two published four-braids from different collections | 12 | 0 | 1 | 12 |
| Distinct named knots with equal full Alexander and Jones polynomials | 33 | 21 | 21 | 33 |
| **Total** | **55** | **23** | **24** | **55** |

The 22 positive rows cover 17 knot types. All 55 pairs and each of their literal braid words are absent from the original 85-case panel. The 33 negative pairs exhaust the collisions through 11 crossings in the pinned table's *chosen handedness*, after excluding the previously used Conway and Kinoshita–Terasaka pair. The input braids have at most six strands and 19 letters. Sources, handedness alignment, selection rules and checkable coefficient vectors accompany the data in `data/` and `alternate/`. A second calculation using 73 named diagrams checked the 43 rows in `data/cases.json`.

## What changed

The local solver keeps the fast frontier evaluator for the normalized bracket. Between its quick closure moves and its old free-group action, it now tries the classical left Garside normal form. It first compares the supplied braids directly. It can also compare cyclic rotations of either word and the endpoints of verified simplifying moves. Search considers the first 32 cuts on each word. The number of strands and exponent sum must agree before the comparison. A matching form proves equality within that braid group. Every saved cut is a conjugation of the braid, which preserves its oriented closure. A mismatch lets the solver continue to other methods. The checker replays the indicated moves and cuts and recomputes the two normal forms. Discovery and replay share the normal-form implementation. Independent comparisons against the faithful Artin action on 3,047 short words and four published SageMath examples test the implementation. [Elrifai and Morton, Algorithms for Positive Braids](https://nsalter.science.nd.edu/teaching/braidsspring2024/elrifaimorton.pdf) · [SageMath braid reference](https://doc.sagemath.org/html/en/reference/groups/sage/groups/braid.html)

For the published pair representing knot 7₇, the saved cuts are 0 and 3. Moving the first three letters of the second braid to the end makes the two normal forms identical. The previous solver exhausted its 1,000 fallback iterations on this pair. The new method supplied the only additional local certificate in the 55-pair run. On the negative pairs, 19 certificates came from finite projective-group conjugacy classes and two from earlier quandle tables. The 12 other negatives and 19 remaining equivalent presentations account for the 31 additions from geometry. [Shinjo and Stoimenow, section 5](https://doi.org/10.1017/nmj.2019.10) · [7₇ in the Knot Atlas](https://katlas.org/wiki/7_7)

For example, the five-element dihedral quandle gives 25 colorings of 10₄₀ and 125 of 10₁₀₃. Those counts directly certify that the two knots differ even though both polynomial vectors agree. Larger published panels of finite quandles already distinguish all tabulated prime knot types through 12 crossings up to reversal and mirror. The point of the present comparison is the empirical cost of finding and replaying a witness on the given braid pair. [Clark, Elhamdadi, Saito and Yeatman](https://doi.org/10.1142/S0218216514500357)

The geometry backend builds each exterior from the actual input braid. SnapPy verifies its canonical retriangulation. The comparison preserves ambient orientation and both signs of the meridian and preferred longitude. Replay starts from the original braids with a different random seed, repeats the verified construction and enumerates all combinatorial isomorphisms of the two canonical triangulations. For a one-cusped oriented knot exterior, an isomorphism inducing the identity on the oriented peripheral basis extends over the meridional filling and respects the oriented core knot. The saved signatures, input hash and enumeration outcomes are in `hyper/`. Replay depends on SnapPy and SageMath and includes the geometric verification again. The geometric method returns unknown on unsuccessful verification. Controls include the trefoil, a chiral mirror, an amphicheiral mirror and the noninvertible knot 8₁₇ paired with its reverse. [SnapPy verification](https://www.math.uic.edu/t3m/SnapPy/verify_canon.html) · [Decorated triangulation signatures](https://snappy.computop.org/triangulation.html#snappy.Triangulation.triangulation_isosig)

## Practical runtime

| Method | Certified pairs used for median | Median discovery | Median replay |
|---|---:|---:|---:|
| Previous algebraic solver | 23 | 21.3 ms | 4.6 ms |
| Updated algebraic solver | 24 | 22.0 ms | 4.6 ms |
| Verified geometric comparison | 55 | 178.5 ms | 189.9 ms |

These are worker computation times. Algebraic times use the per-pair median of two runs with separate fresh workers for discovery and replay and a cleared Garside cache. Geometric times are from a separate run with the same one-second cap per operation. For geometry the median elapsed time including worker overhead was 190 ms for discovery and 205 ms for replay. Importing SnapPy and Sage's bindings took another 1.27 s and 1.17 s respectively, once per batch. The separate 30-second-cap run also certified and replayed all 55. One deadline applies to the entire pair, with a fresh deadline for replay. The algebraic fallback also retained its 1,000-iteration cap. A deadline or exhausted search counts as unresolved.

On the original panel, the median cumulative discovery times over five paired passes were 129.6 ms previously and 128.6 ms with the update. Replay took 50.5 ms and 51.5 ms respectively. Both certified 85/85. The small differences give little reason to expect a blanket speedup.

### Does checking algebra first save time?

A separate, paired Sage run tried the local solver for up to 100 ms before starting geometry on unresolved cases. Both strategies certified and freshly replayed 55/55. They used the same pre-imported environment. The local-first strategy obtained 22 local certificates and used geometry for the other 33. Setup time was 1.77 seconds for the shared process. The following elapsed times include worker overhead.

| Strategy | Total discovery | Total replay | Total for both | Median per pair for both |
|---|---:|---:|---:|---:|
| Verified geometry immediately | 11.50 s | 11.80 s | 23.29 s | 0.413 s |
| Up to 100 ms on algebra, then verified geometry | 11.32 s | 7.02 s | 18.35 s | 0.451 s |

Total time fell by 21.2% in this single sweep, with most of the savings in replay. The median pair took longer with algebra first. Thirty-three pairs spent the local budget and then required geometry. The threshold was chosen while exploring this panel. The experiment gives a workload-specific tradeoff between batch cost and typical response time. Raw measurements and the executable routing comparison are in `cascade/`.

The eight constructed control pairs in `controls/` isolate word growth in the old Artin-action implementation. All eight passed the new certificate check and a separate single braid-move check. On the six longer pairs the old action exceeded its 4,096-symbol cap after reading 16 letters. The 388-letter pair took under 2 ms to discover on the recorded run. These timings cover the normal-form certificate stage including the greedy simplifier. The case study of 8₁₂ is recorded separately because it was selected after searching for direct braid equality. Both the old and new solvers certified it.

## Reproduce

Run from the directory containing this README. A pair file is a JSON array of two `[strand_count, signed_word]` entries. For example, materialize the 7₇ input and use the local solver as follows.

```sh
python -m pip install -r engine/requirements.txt
python -c 'import json; c=next(c for c in json.load(open("data/combined.json")) if c["id"]=="exchange-7_7"); print(json.dumps(c["pair"]))' > pair.json
python compare_pair.py pair.json --backend local --certificate proof.json
python compare_pair.py pair.json --backend local --verify proof.json
python -m unittest discover -p 'test_*.py'
python assemble.py
python benchmark.py --regression --repeats 5
OPENBLAS_NUM_THREADS=1 python benchmark.py --cases data/cases.json --seconds 1 --repeats 2
OPENBLAS_NUM_THREADS=1 python benchmark.py --cases alternate/exchange_benchmark.json --seconds 1 --repeats 2
python controls/stress.py
```

For the geometric backend use Python in a SageMath environment containing SnapPy, following `hyper/README.md`. To re-run the one-second batch and combine results:

```sh
python hyper/compare.py discover --cases data/combined.json --outdir hyper/one_second --timeout 1
python hyper/compare.py replay --cases data/combined.json --outdir hyper/one_second --timeout 1
python summarize.py
```

`results/paired_cases.csv` lists every timed input and `results/summary.json` gives totals. Each local JSONL result includes its certificate when discovery succeeded. The geometric logs store the certificate and replay evidence separately. Linux was used for benchmarking. Subprocess deadlines use POSIX fork. Data regeneration uses additional pinned packages specified in `data/requirements.txt`.

## Scope of the result

The public algorithms for canonical braid forms and certified hyperbolic comparison predate this work. The contribution here is their measured performance on newly assembled presentations, with the witnesses, timing data, rejection tests and input conventions needed to reproduce the comparison. The per-pair times give no worst-case polynomial bound for knot equivalence. The 55 cases do not measure coverage for satellites, composites, arbitrary torus knots or arbitrarily large diagrams. The tested geometric procedure needs both exteriors to pass verification. Published high-crossing censuses already combine several algorithms to classify much larger collections. [Burton, The Next 350 Million Knots](https://doi.org/10.4230/LIPIcs.SoCG.2020.25)
