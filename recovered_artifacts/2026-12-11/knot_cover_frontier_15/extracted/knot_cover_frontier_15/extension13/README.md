# How far can cover homology identify a knot?

Seven sheets suffice to distinguish all **313,230** nontrivial prime knot representatives through 15 crossings. The experiment compares the integral first homology groups of all connected unbranched covers of the knot exterior at each degree, retaining multiplicities. The knot table contains one representative up to reflection and reversal. This invariant has the same value on those variants.

| Maximum crossings | Cumulative prime table entries | Least sufficient maximum degree | Pairs still tied one degree earlier |
|---:|---:|---:|---:|
| 12 | 2,977 | 6 | 22 |
| 13 | 12,965 | 7 | 1 |
| 14 | 59,937 | 7 | 13 |
| 15 | 313,230 | 7 | 94 |

At fifteen crossings cumulatively, degree five leaves 16,436 pairs tied. Degree six leaves 177 names in 87 groups. Seven-sheeted cover counts distinguish 89 of the 94 pairs. The integral homology distinguishes the remaining five despite their equal numbers of covers. The lookup database contains 1,138,024 knot-degree spectra. The census skipped later tests for names already separated. A second aggregation of the final SQLite data found zero missing spectra needed for any of the four cutoffs. [Census method and checks](census/README.md) · [Independent partition and query audit](catalog/audit15.json)

Given a braid promised to represent a name on the table up to these symmetries, lookup gives a unique name. For an arbitrary braid, a matching name is a candidate. An explicit checked diagram path proves that two signed input diagrams represent the same oriented knot. A difference of oriented knot invariants can instead certify inequivalence. A practical search that has exhausted its time returns `unknown`.

A separate program reconstructed the seven-sheeted cover counts of all 177 names tied at degree six. Its counts independently verify 89 of the final 94 pair distinctions. For all five equal-count pairs, separate full integral homology computations verified the distinction. In total 148 of the 177 full seven-sheeted histograms received an independent replay. At earlier degrees, all 313,230 double-cover homologies were checked by an independent integer matrix computation. Higher degrees were cross-checked on samples as documented in the census notes. [All 94 independently checked final distinctions](census/higher/release_gate.json) · [Independent seven-sheet counts](checkcounts/README.md) · [Full histogram replays](census/higher/deep_replay.json)

## Diagram queries and practical coverage

The fifteen-crossing lookup identified the expected name on all 34 original transformed or independent diagram queries. A fresh stratified sample comprised three alternating and three nonalternating names at each of 13, 14 and 15 crossings. Both a transformed DT-derived braid and its reflected presentation entered the same 313,230-name lookup. All 36 returned the expected singleton. The median was 0.179 seconds per query. The recorded time depends on the machine, SQLite layout and ensemble of braids. These 36 queries test candidate retrieval. [Fresh signed query inputs and results](catalog/upper_queries.json)

For positive oriented certificates, the original independent Vogel-diagram panel improved from 9/12 to 12/12. The 34 earlier controls also passed in this run. The three recovered paths contain 13, 12 and 15 verified bridge moves. A separate geometric check determined which sign matches in each case. In a fresh six-name test with both signs tried, four names obtained a move certificate at the initial two-second total search allowance per candidate. The same search with a six-second allowance certified the other two in a retrospective follow-up. An independent geometric check verified them as well. [Move evidence and budgets](moves/README.md) · [Fresh-panel follow-up](moves/fresh_miss_followup.json) · [Geometric verification](geometry/README.md)

## Theorems and limits

* For every pair of torus knots specified by their parameters, there is an exact arithmetic formula for the first cover degree that distinguishes them, with infinity for identical types up to the symmetries. For distinct types with at most $N$ crossings, the largest required degree is asymptotic to $\sqrt{N}$, with leading constant one. The code checks the formula against 276 comparisons constructed from braids. [Formula, proof and examples](torus/pair_degree.md)
* Given an arbitrary explicit braid promised to close to a torus knot or the unknot, a separate algorithm recovers its parameters and handedness in polynomial bit time using directly computed cyclic-cover homology and the ordinary signature. The input promise matters. The included Kinoshita–Terasaka control gives the decoder's unknot answer on a nonpromised knot. Polynomial-time candidate torus parameter recovery was previously known. [Decoder and prior art](decoder/README.md)
* For general prime knots, a family of Whitehead doubles shows that the degree needed to distinguish the complete table through $N$ crossings grows at least linearly, if a finite cutoff exists. The proof gives a limiting lower bound of $1/6$ on the ratio of cutoff to crossing budget. The obstruction persists for a fixed finite list of ordinary quandle coloring counts. [Proof and precise quantifiers](theory/cover_depth.md)
* For composite knots, different knots can have identical cover spectra in every degree. Adding a fixed finite catalog of ordinary quandle counts and the classical signature still allows explicit collisions. A construction also accommodates any fixed finite list of rational-valued connected-sum additive invariants. [Combined obstruction](theory/combined_obstruction.md)
* There are explicit **smoothly slice** composite knots that remain distinct even up to mirror, yet agree on the chosen quandle counts, every unmarked cover-homology multiset, and every smooth concordance invariant simultaneously. The same note constructs two distinct **prime** slice knots tied through 96 sheets for the seven project quandles. Both prime knots have diagrams with at most 810 crossings. These examples are proved from the satellite constructions. They were not enumerated through 96 sheets. [Slice knots, proofs and exact examples](theory/slice_obstruction.md)

The all-degree composite example for the seven project quandles is supplied as two explicit 11-strand braids with 1,554 crossings apiece. These are presentation lengths. The proof establishes the collision for all degrees. The generator also checks component counts, and its small controls were run using Regina. [Literal braid pair](theory/slice_pair_97.json) · [Generator and framing convention](theory/slice_braids.py) · [Computational checks](theory/slice_braid_checks.json)

The general exhaustive Reidemeister fallback is a separate complete decision procedure by an existing theorem. For realistic inputs its universal bound is prohibitive. Ordinary finite searches output a negative conclusion only if they find a checked distinguishing witness. The practical pair comparator has no proved polynomial-time worst-case guarantee. [Complexity by input and stage](complexity.md) · [Exhaustive algorithm and verification](complete/README.md)

## Run the index and check a certificate

Use Python 3.12 on a POSIX system. Commands start in the extracted release root. The shipped SQLite index is ready for queries. Rebuilding the accelerated census requires a C++17 compiler. The optional verified hyperbolic comparison uses SageMath as described in the geometry notes.

```sh
python -m pip install -r extension13/requirements.txt
python extension13/catalog/lookup.py extension13/decoder/example.json --through 15
python extension13/catalog/audit.py --through 15
python extension13/compare.py extension13/decoder/square_granny.json --save-certificate square-cert.json
python extension13/compare.py extension13/decoder/square_granny.json --verify square-cert.json
python extension13/compare.py extension13/catalog/degree7_example.json --cover-degree 7 --seconds 30
python extension13/torus/pair_degree.py 4 11 8 11
python extension13/decoder/torus_decode.py extension13/decoder/example.json
```

The degree-seven pair example compares the braids for $13a_{1461}$ and $13n_{1579}$ directly, using no table membership promise. Their degree-six histograms agree. They have 13 and 20 connected seven-sheeted covers, respectively. The tool recomputes each histogram to verify the inequality. [Pairwise discovery and replay check](catalog/degree7_pair_check.json)

## Stopping point

The finite endpoint is the complete prime table through 15 crossings, verification of the original three missed equivalences, and an explicit obstruction to extending the finite success to a general equivalence claim. Increasing the table to 16 crossings could change the measured cutoff. It cannot establish completeness of the invariant for arbitrary knots. Whether the entire sequence of unmarked cover homologies distinguishes all **prime** knots up to mirror and reversal remains unresolved by this work. No claim of a new general polynomial-time knot equivalence algorithm or priority for these calculations follows. [Data sources and closest prior work](SOURCES.md)
