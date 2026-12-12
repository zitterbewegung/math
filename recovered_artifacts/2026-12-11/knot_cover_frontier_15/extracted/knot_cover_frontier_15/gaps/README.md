# Knot equivalence from two braid words

The updated solver recovered the 12 unresolved negative comparisons on the original 55-pair panel and the earlier positive comparison for knot 9₅. Each accepted answer has a certificate that can be replayed against both submitted braid words. Inputs are oriented classical knots in an oriented three-sphere, each given by the single-component closure of a signed braid.

## Coverage and timings

| Panel | First updated configuration | Final configuration |
| --- | ---: | ---: |
| Original 55, including 22 equivalent and 33 distinct pairs | 55/55 | 55/55 |
| Earlier nine-crossing panel, 10 equivalent and 10 distinct | 20/20 | 20/20 |
| Fresh panel, 10 equivalent and 20 distinct | 30/30 | 30/30 |
| Remaining 162 twelve-crossing Alexander–Jones ties | 160/162 | 162/162 |
| Earlier regression suite | 85/85 | 85/85 |

The previous local solver scored 43/55 on the original panel and 12/30 on the fresh panel when measured under the same conditions. The 20 fresh negatives and the 162 remaining negatives together exhaust the 182 distinct-name pairs among the 2,176 exactly twelve-crossing prime knots with identical full Alexander and Jones polynomials in the pinned KnotInfo table's handedness. The first 20 are all alternating and were chosen by numeric order before evaluation. The solver receives only braid words and strand counts. The panel manifests include reference names for scoring. See [selection and source data](holdout/README.md).

The first updated configuration had two misses on the twelve-crossing census, 12a131/12a133 and 12a606/12a715. A quandle with 84 elements gave 84 and 1,596 colorings on the first pair. Degree-six cover homology distinguished the second. Adding these fallbacks gave 182/182 in a rerun of the entire census. This last result includes tuning on the two misses. The five rows above represent 352 comparison records.

Two workers run per comparison. Each operation receives one second after library setup, with separate budgets for discovery and fresh-process replay. On the original 55 the final median was 28.0 ms to find a certificate and 13.6 ms to replay it. Total discovery wall time summed over the 55 inputs was 2.47 s. The 11-move proof for 9₅ took 286 ms to find and 4.6 ms to replay in the integrated benchmark. These measurements used Linux x86-64 and Python 3.12.14. They depend on hardware, presentation, process startup and the search budget. No general polynomial-time bound follows from the measurements.

## Three ways to close the original 12 gaps

1. Four fixed finite quandles distinguish all 12 by their ordinary coloring counts. Each coloring assigns elements of one finite set to arcs and obeys its crossing rule. The quandle axioms give a bijection on colorings under each Reidemeister move. Different counts therefore certify different knots. The same four tables, chosen on the original gaps, separated 163/182 twelve-crossing ties. [Counts and independent replays](quandles/README.md)
2. Three finite permutation-group targets distinguish all 12 by counting representations with a prescribed meridian and recording the preferred longitude image. Four of the successes require the longitude distribution when using the reported witness target. The same three targets separated 169/182 twelve-crossing ties. [Targets and proof details](groups/README.md)
3. Fixed-degree cover homology distinguishes all 12, three first at degree four and nine at degree five. Equivalent exteriors have a bijection between their connected covers of each degree that preserves integral homology. A difference in the multiset certifies inequivalence. Degrees two through five separated 175/182 twelve-crossing ties. Degree six subsequently distinguished the remaining seven, with independent group-presentation calculations for all seven. [Cover multisets and replays](covers/README.md)

To prove equivalence, the solver searches diagram moves in both directions and checks a common diagram. A narrow search through shortest routes enabled the 9₅ proof. Detailed timings and held-out controls are in [diagram search](bridge/README.md). The combined solver runs without Sage or a hyperbolic structure.

## A reusable seven-number invariant

The 33 tied pairs from the original panel and the 182 from the twelve-crossing census give 215 distinct-knot comparisons. We evaluated all 15 candidate tables on all 381 distinct input braids. An exhaustive subset search identified seven tables that together distinguish all 215 pairs. An independent scalar implementation reconstructed each of the 2,667 values for this seven-table vector. No subset of six among these specific 15 covers all 215. Other catalogs could admit smaller subsets. The seven were chosen using the full data. A new pair can be evaluated with the frozen vector using the command below.

| Coordinate | Quandle identifier | Order |
| ---: | --- | ---: |
| 1 | rig-12-3 | 12 |
| 2 | rig-20-2 | 20 |
| 3 | rig-30-3 | 30 |
| 4 | rigclass-1512-779-84-1 | 84 |
| 5 | rigclass-288-1025-48-1 | 48 |
| 6 | rigclass-576-8652-72-2 | 72 |
| 7 | rigclass-720-765-90-2 | 90 |

For every positive odd n we determined exactly when T(2,n) gives the unknot’s seven values. It happens if and only if n is coprime to 15. A two-strand crossing permutes ordered pairs of colors. Only the nontrivial cycles of odd length can contribute extra fixed points to an odd power, and the seven tables have precisely 3, 5 and 9 as nontrivial odd cycle lengths. The first nontrivial example is T(2,7). Its determinant is 7, while the unknot has determinant 1. The full solver separated these two knots by a degree-two cover certificate. [Cycle computation and proof](quandles/torus_period.md) · [Exact counts](results/torus_control.json) · [Cover certificate](results/torus_solver_certificate.json)

An adaptive choice of a dihedral quandle resolves every such collision within the positive two-strand torus family. If the two exponents have different magnitudes, choose the larger magnitude m. The Fox coloring count for exponent n is m gcd(m,n). It equals m² on the larger exponent and is strictly smaller on the other. The standalone checker reads signed braid words on one or two strands and uses this formula. For the unknot and T(2,7) it returns 7 and 49. Opposite signed exponents of equal magnitude have equal Fox counts. Presentations on more than two strands are outside this shortcut; the general solver accepts them.

For a quandle of order q and a braid word of length m on b strands, direct fixed-point enumeration takes O(qᵇ(m+b)) elementary color operations with an explicit operation table. This bound applies to the direct calculation of a coordinate. The solver also exploits propagation from small sets of generating arcs, and its separate searches have different costs. The timeout can produce an unknown on any unhandled input.

## Run on an unlabeled pair

Run these commands from the unpacked root with a POSIX Python 3.12 environment. The example JSON is an ordered array of two braids. Each braid consists of its strand count and a list of signed, one-indexed Artin generator numbers. Use the same encoding for your own knots.

```sh
python -m pip install -r gaps/requirements.txt
python recovery/portfolio.py gaps/example_pair.json --no-sage --certificate proof.json
python recovery/portfolio.py gaps/example_pair.json --no-sage --verify proof.json
python gaps/quandle_profile.py --pair gaps/example_pair.json --small
python gaps/quandle_profile.py --braid gaps/example_braid.json --small
python gaps/two_strand_fox.py gaps/example_torus_pair.json
```

The command-line solver uses the final configuration by default. Add `--previous` to run the preceding local solver. The following commands replay the saved evidence or rerun discovery. The final two overwrite only the corresponding timing outputs in the extracted copy.

```sh
python gaps/verify_release.py
python gaps/check_profile.py
python gaps/covers/audit.py
python gaps/groups/audit.py
python gaps/benchmark.py main --extended
python gaps/benchmark.py remaining --extended
```

Full timing logs, certificates and summaries for the final run are in `gaps/results/extended/`. The first-pass measurements remain in `gaps/results/`. The intermediate timing attempt in `gaps/results/extended_initial/` used a slower degree-six backend. The older benchmark and solver records are documented in `forward/README.md` and `recovery/README.md`. Separate experiments with knot Floer and Khovanov homology, ordinary HOMFLY-PT and a cable Jones evaluation are in `gaps/homology/` and `gaps/polys/`.

## Relation to earlier work

Clark, Elhamdadi, Saito and Yeatman found 26 finite quandles that distinguish all 2,977 prime oriented knot representatives through twelve crossings up to reversal and mirror image. Their classification test covers a larger set than the seven-table experiment here. Eisermann introduced the finite-group longitude polynomial. Fixed-index subgroup abelianizations are an established technique implemented by Regina. This work supplies a measured solver on raw braids, paired benchmarks, explicit witnesses and independently reproducible counts. The selected panels establish finite coverage. A guarantee that a certificate will be found for every pair of diagrams remains open for this solver. [Clark et al.](https://arxiv.org/abs/1312.3307) · [Eisermann](https://arxiv.org/abs/0707.3895) · [Regina](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html)
