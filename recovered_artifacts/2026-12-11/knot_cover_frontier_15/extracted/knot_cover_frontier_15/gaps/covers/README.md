# Finite-cover homology from closed braids

For each tested degree d, enumerate the connected, unbranched d-sheeted covers of the knot exterior up to isomorphism over the exterior. Record the multiset of integral first homology groups. Any knot isotopy gives a homeomorphism of the exteriors and a multiplicity-preserving bijection between their covers at each degree. Distinct multisets therefore certify inequivalence, including for oriented knots. The method uses the abstract group and cannot distinguish knots solely by ambient or knot orientation when the exteriors have isomorphic groups. A matching finite list produces an unknown result.

## Implementation and replay

- `cover_homology.discover(pair)` accepts the ordered literal pair of `[strand_count, signed_word]` endpoints. It checks the strand permutations for one-component closures, constructs exterior triangulations using `exterior(with_hyperbolic_structure=False)`, enumerates covers, and computes their integral homology groups. It returns the first distinction or `None`. The default degrees are 2, 3, 4, 5 in order. The algorithm does not compute or certify hyperbolic shapes and uses no census labels.
- Every certificate includes the ordered input's SHA-256, the first differing degree in the specified schedule, and the full histograms of every tested degree up to that point. Each histogram row is `[invariant_factors, multiplicity]`, is sorted lexicographically, and encodes each free cyclic summand by a trailing zero. For example, `[[2, 2, 0, 0], 1]` means one cover with first homology ℤ/2 ⊕ ℤ/2 ⊕ ℤ². Equal-degree covers with the same homology contribute separate multiplicities.
- `raw_replay.replay(pair, cert)` constructs the crossing relations directly from the braid. Each crossing has an overpass o, incoming underpass u, outgoing underpass v and sign s. The relation is v = oˢ u o⁻ˢ. Joining bottom endpoints to their corresponding top endpoints identifies the generators representing the same arc. The checker picks seed meridians, propagates these equations in either direction, substitutes the resulting expressions and retains the remaining relators. Each substitution eliminates a generator using a defining relation.
- A connected degree-d cover corresponds to a transitive action of this group on d sheets, modulo relabeling. On a knot all meridians are conjugate. The raw checker ranges over every conjugacy class in the symmetric group, pins the first seed to one representative and tries all class members for the other seeds. It checks the remaining relations, removes assignments related by the centralizer of the pinned seed, and tests transitivity. Every surviving orbit contributes exactly once.
- The checker lifts the one-vertex presentation complex using the resulting permutations. It removes the edges of one spanning tree from the lifted generators and writes down the signed traversal count of each remaining edge in each lifted relator. The integer Smith normal form of this matrix gives the abelianization of the cover subgroup. Presentation complexes with the same fundamental group have the same first homology after lifting to the corresponding subgroup. Through degree 6 the default raw route needs Python and SymPy only. The common code shared with discovery handles the input validation, digest and output formatting.
- `cover_homology.replay(pair, cert)` reruns discovery. For an additional implementation of subgroup enumeration on the triangulation, pass `backend="snappea"`. The fast default uses `backend="low_index"`. The algebraic raw checker above separately reconstructs both the group and the first homology.
- Explicit discovery schedules may use any strictly increasing subset of degrees 2 through 7, for instance `discover(pair, degrees=(6, 7))`. The caller supplies any wall-clock limit. A failed or interrupted enumeration yields no distinction. At degree 7, `raw_replay` defaults to Regina's native group routines. This builds and simplifies a presentation directly from the unreduced crossing equations, enumerates subgroups and computes their abelianizations. Specify `backend="regina"` in raw discovery or replay to use this implementation at any supported degree. Its time grows rapidly with degree and presentation size. The original permutation checker remains the default through degree 6.

## Measurements

The benchmark timed warmed libraries, with module import time reported separately. All measurements in the table are standalone stage times without an imposed time budget. Replays return only negative certificates. Equivalent controls remained unknown as intended.

| Fixed evaluation | Distinguished | First separating degree | Median discovery | Median independent comparison |
| --- | ---: | --- | ---: | ---: |
| Twelve unresolved development negatives | 12/12 | 3 at d=4, 9 at d=5 | 19.5 ms | 34.7 ms |
| Twenty fresh twelve-crossing polynomial ties and ten equivalent controls | 19/20 negatives, 0/10 equivalent controls flagged | 1 at d=3, 5 at d=4, 13 at d=5 | 18.6 ms | 20.3 ms |

On the remaining 162 twelve-crossing ties, the same fixed degree sequence separated 156 pairs, with all 162 outcomes independently reproduced. Five pairs first differed at degree 2, three at degree 3, 36 at degree 4 and 112 at degree 5. Median discovery took 17.2 ms and median raw comparison took 23.4 ms. The combined fixed-schedule cover-only coverage across both twelve-crossing sets was 175/182. A post-holdout degree-six follow-up separated all seven remaining pairs, bringing the retrospective total to 182/182. For those seven, Regina native subgroup enumeration and independent meridional-permutation enumeration with integer Smith form produced identical exact spectra. The separate timings and certificates are in `census_six.json`.

All 31 negative certificates in the development and initial holdout evaluations were independently reconstructed from braid words with the integer Smith calculation. Cover counts alone through degree 5 distinguish seven of the twelve development gaps. The other five have equal numbers of covers throughout those degrees. For 11a₂ and 11a₁₁₆, each knot has two degree-five covers. Both have one with homology ℤ/41 ⊕ ℤ/41 ⊕ ℤ. The second groups are ℤ/2 ⊕ ℤ/2 ⊕ ℤ² and ℤ/2 ⊕ ℤ², respectively.

The single d≤5 holdout tie is 12a₇ versus 12a₁₄. An additional, post-holdout d=6 experiment finds six covers on each side. The first knot has one with homology ℤ³ and the second has none with that group. Both discovery and independent raw replay verified the full spectra. This experiment and the subsequent degree-seven API verification are recorded separately from the fixed evaluation.

## Reproduction

The measured environment used Python 3.12.14, SnapPy 3.3.2, Spherogram 2.4.1, low-index 1.3 and SymPy 1.14.0. The optional native subgroup checker used Regina 7.4.1. From the extracted project root run the following commands.

```sh
python -m pip install 'snappy==3.3.2' 'spherogram==2.4.1' 'low-index==1.3' 'sympy==1.14.0' 'regina==7.4.1'
python gaps/covers/benchmark.py forward/data/combined.json /tmp/cover-development.json --unresolved recovery/portfolio_results.json
python gaps/covers/benchmark.py gaps/holdout/cases.json /tmp/cover-holdout.json
python gaps/covers/audit.py
python gaps/covers/benchmark.py gaps/holdout/remaining/cases.json /tmp/cover-remaining.json
python gaps/covers/audit_portfolio.py /tmp/cover-portfolio-audit.json
python gaps/covers/census_six.py
```

`development.json` and `holdout.json` record exact certificates, labels for scoring, dependencies, input-file hashes and timings. `counts.json` records the cardinalities across all four default degrees even when an earlier homology mismatch was available. `audit.py` rechecks all archived certificates, rejects substituted inputs and altered fields, counts the covers independently and repeats the separate degree-six comparison.

## Prior art

Finite-cover homology is an established knot invariant. Hartley and Murasugi investigated homology invariants of branched and unbranched covers, and Ueki reviews their computational use in distinguishing knots. Regina explicitly documents the fixed-index multiset of subgroup abelianizations. SnapPy and low_index provide existing enumeration routines. The contribution here is the measured coverage on these input panels, raw-braid certificate format and independent reconstruction. [Hartley and Murasugi, 1978](https://doi.org/10.4153/CJM-1978-057-6) · [Ueki, 2018](https://doi.org/10.2140/agt.2018.18.3013) · [Regina GroupPresentation](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html) · [SnapPy covers](https://snappy.computop.org/manifold.html#snappy.Manifold.covers) · [low_index](https://github.com/3-manifolds/low_index)
