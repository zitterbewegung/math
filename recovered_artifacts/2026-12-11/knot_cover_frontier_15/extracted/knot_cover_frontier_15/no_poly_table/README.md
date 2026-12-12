# Knot identification without Alexander or Jones

The lookup takes a braid word on a specified number of strands. It counts colorings and compares finite covers, then tries to prove that the query and the surviving table representative have equivalent oriented closures. The standalone pair solver also accepts two arbitrary single-component closed braids. Neither production path evaluates a knot polynomial.

## What the index distinguishes

All 2,977 named prime KnotInfo representatives from three through twelve crossings have distinct signatures consisting of the integral first-homology multisets of their connected unbranched knot-exterior covers of degrees 2 through 6. Degree 5 leaves 22 pairs tied even after all lower degrees have been included. Thus six is the smallest sufficient maximum degree for **this sequence of invariants on this finite table**. The implementation starts with all rows and computes the next degree only on groups that are still tied. An invariant difference persists after later coordinates are added, so this procedure establishes the finite claim without filling unused coordinates. All 8,711 spectra actually used were independently computed by subgroup enumeration in Regina and by explicit symmetric-group actions with integer Smith normal form.

| First filter and subsequent refinement | Rows uniquely identified among the 2,977 | Pairs still tied |
| --- | ---: | ---: |
| Seven ordinary finite quandles | 1,686 | 4,389 |
| Seven quandles plus cover homology through degree 2 | 2,867 | 61 |
| Through degree 3 | 2,951 | 13 |
| Through degree 4 | 2,959 | 9 |
| Through degree 5 | 2,973 | 2 |
| Through degree 6 | 2,977 | 0 |

The seven finite quandle tables were previously chosen using known pairs with tied polynomials. This experiment freezes those choices, reads only the names, crossing numbers and braid data to build the new index, and recomputes every coloring. A second implementation verified all 20,839 table counts. The seven reduce the number of cover spectra required to establish uniqueness from 8,711 to 1,449. Constructing and independently checking the cover-only index took about 30 s. The hybrid run took 13.45 s for the primary coloring index and 3.83 s for both cover computations, plus approximately 13 s for the separate coloring audit on four workers.

A lookup follows a decision tree of nested candidate sets. At each node the next quandle minimizes the sum of squared bucket sizes on the reference data, with ties broken by fixed table order. At a leaf that still contains multiple names, cover homology refines the candidates. The optional ten-prime Fox filter can be applied before building the quandle subtrees. The Fox step alone isolates 11 entries, often filters quickly, and runs in O(Lb + 10b³) bounded-residue arithmetic operations for L generators on b strands. It measures information related to the knot determinant without evaluating Alexander. The general coloring code searches for a set of seed arcs and enumerates assignments to the remaining unpinned seeds. Search for the seeds and cover enumeration can grow rapidly. These timings and finite-index results give no general polynomial-time bound.

## Identification and proof

Under the promise that the query represents one of the particular tabulated knots in the table conventions, the filter uniquely identifies the row. For unrestricted input a single candidate still requires confirmation. Integral cover homology in particular is insensitive to knot orientation and reflection. The positive checker replays diagram changes or closed-braid word moves on the literal input and reference. A timeout yields unknown. The interval for positive search and replay is one second per candidate. Initial indexing and filtering fall outside this budget.

| Test | Result |
| --- | --- |
| Direct comparison on the original development panel, with no polynomial fallback | 22/22 equivalent, 33/33 inequivalent certified |
| 24 freshly generated presentations, crossing strata 10 through 12 | 24/24 table names certified |
| 10 historical diagram queries | 10/10 certified. Original construction used Jones for mirror alignment. |
| Independent diagrams from a fresh set of 12 knots, both mirror conventions tried | After correcting a source numbering difference, all 12 expected names survived filtering and nine names had a positive move certificate. |
| Outside-table controls | Neither the unknot nor T(2,13) received a table-name certificate. |

The 24 fresh generated presentations use conjugations and signed stabilizations. The positive checker does not receive the generating moves. The independent-diagram test used a Vogel braid constructed from each separate tabulated diagram and submitted both signs to avoid any polynomial alignment. The initial literal-name test produced eight expected matches out of twelve and a ninth certified match to another name. Spherogram's label 10_165 corresponds to KnotInfo's 10_164. A separate rerun for KnotInfo's 10_165 used the HT alias 10n_37. The corrected result was nine of twelve, with three names still lacking a proof at this budget. The raw and corrected results, and their certificates, are both in vogel_results.json. [Sage documentation on knot numbering](https://doc.sagemath.org/html/en/reference/knots/sage/knots/link.html)

The unknot illustrates the distinction between a singleton and a proof. The quandle-first search stopped at a unique candidate, 12n_430, because lower-degree invariants suffice to separate that row from other named entries. A direct fifth-degree comparison rejects the candidate. The unknot has only one connected five-sheeted cover, while 12n_430 has three. The public lookup returned unknown.

The cover-only lookup also re-queried all 2,977 original braid presentations and returned the expected singleton for each. Its warm median filtering time on the 24 fresh generated diagrams was 1.37 ms, and 0.88 ms on the ten historical queries. Its standalone CLI can also request a checked move proof.

## Timing comparison

On the 24 generated and ten historical queries, five interleaved passes gave median filtering times of 1.73 ms for the quandle/cover index and 3.43 ms for our previous exact Alexander/Jones index. The former was faster on 28/34 queries. For the slowest input to each method, median times were 213 ms and 127 ms respectively. Summing the individual medians gave 589 ms and 360 ms. The hybrid returned one candidate for each query. The polynomial index returned one candidate on 33 and two candidates on one. These measurements compare our two implementations on these inputs and exclude setup and proof search. Only the optional timing comparator computes the polynomial baseline.

## Run

Use Python 3.12 on a POSIX system with fork. From the extracted project root run:

```sh
python -m pip install -r gaps/requirements.txt
python no_poly_table/cover_only.py --query no_poly_table/example_query.json --prove
python no_poly_table/search.py no_poly_table/example_query.json
python no_poly_table/search.py gaps/example_braid.json --fox-first --filter-only
python -m no_poly_table.compare gaps/example_pair.json --seconds 1 --save-certificate proof.json
python -m no_poly_table.compare gaps/example_pair.json --verify proof.json
python no_poly_table/queries.py
python no_poly_table/audit_release.py
python -m unittest no_poly_table.test_proof
python no_poly_table/vogel.py
```

A single query JSON has the form [strand_count, signed_generator_list]. A pair consists of two such arrays. The lookup's JSON output includes candidates, intermediate counts, any checked certificate, and elapsed times. The supplied indexes are sufficient for queries. To rebuild the source table, install the pinned data package from forward/data/requirements.txt and run index.py build, index.py audit with the source CSV, then refine.py. Running cover_only.py --help shows the independent cover-only workflow. Historical project directories include previously used polynomial routines and support reproduction of the optional comparison. The no_poly_table command-line solvers select the polynomial-free paths.

Knot data come from Livingston and Moore's KnotInfo. The braid file is pinned to database-knotinfo 2026.11.2 and source hashes are in index_summary.json. The redistribution includes the data package's license and the finite-quandle catalog license. Finite quandle classification through 12 crossings was previously achieved by Clark, Elhamdadi, Saito and Yeatman. Gardam used low-index subgroup invariants in a larger hyperbolic-manifold census. The project result is the exact cutoff and cross-checked implementation on this particular table, plus measured behavior on submitted braids. Priority for the exact cutoff is unestablished. [KnotInfo](https://knotinfo.org/) · [Clark et al.](https://arxiv.org/abs/1312.3307) · [Gardam](https://arxiv.org/abs/1805.02697) · [Regina](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html)
