# Executed Regina knot-filter pilot

All 2,977 nontrivial prime census knots through 12 crossings were processed, along with two derived diagrams per knot. This gives 5,954 derived diagrams and 8,931 evaluated diagrams in total. The selected invariant order reduced median total heldout query time by a factor of 2.68 on this machine. Stronger polynomial tests substantially reduced collisions, while 576 root knots still share a fingerprint with another census entry.

## Corpus and conventions

The input is Regina's complete 3–12 crossing archive at https://www.maths.uq.edu.au/~bab/knots/all_3-12.tar.bz2. Its SHA-256 is b15b948460d168a095089c089ac360250663ffd108992fececfacf960d772639. The engine is Regina 7.4, with SymPy 1.14.0 for exact Smith normal forms.

The census equivalence convention ignores mirror image and reversal. Jones and HOMFLY-PT values are separately normalized over reflection. This creates valid coarse invariants, with possible additional collisions compared with a joint normalization. Classical signature was omitted from this pilot. The results measure the Alexander/coloring stages and added polynomial stages. The full earlier fingerprint including signature remains unmeasured.

## Discrimination within the census

A singleton is a fingerprint bucket containing exactly one of the 2,977 entries. Ambiguous pairs count unordered distinct root pairs that the panel leaves together.

| Panel | Singleton knots | Ambiguous knots | Ambiguous pairs |
| --- | ---: | ---: | ---: |
| Seven dihedral counts | 5 | 2,972 | 686,029 |
| Alexander | 1,145 | 1,832 | 2,369 |
| Alexander + Seven dihedral counts | 1,225 | 1,752 | 2,000 |
| Alexander + Full Fox Smith data | 1,227 | 1,750 | 1,989 |
| Alexander + Full Fox Smith data + Jones | 2,401 | 576 | 333 |
| Alexander + Full Fox Smith data + Jones + HOMFLY-PT | 2,401 | 576 | 333 |

The sampled dihedral moduli are 3, 4, 5, 7, 11, 13 and 17. The full Smith data encodes the exact coloring counts for every modulus, after unit factors are removed. It improves the Alexander-plus-sampled-count singleton total by two knots in this experiment. Adding Jones gives the largest observed gain. HOMFLY-PT supplies no additional separation after the full other panel on this corpus, although it can be useful earlier in a cascade because its computation costs and partitions differ.

This is finite-table discrimination. Equal invariant values leave a candidate bucket. A singleton identifies a knot under a table-membership promise. General equivalence requires a checked path or another complete topological method.

## A measured speed improvement

The 801 roots through 11 crossings were used to choose the lowest estimated training cost among all 24 orders of four feature stages. The resulting order was:

1. Jones.
2. HOMFLY-PT.
3. Full Fox Smith data.
4. Alexander.

The fixed comparison order was Alexander, full Fox Smith data, Jones, HOMFLY-PT. Both pipelines stop when at most one reference candidate remains. This experiment selects one global order using data. A future policy can choose a stage separately inside each collision bucket.

The order was frozen before evaluation on one derived diagram of each of the 2,176 12-crossing roots. All 2,977 roots remained in the reference index. Every derived diagram followed its parent into the same train/test split.

| Metric | Fixed order | Selected order |
| --- | ---: | ---: |
| Median total query time across 3 passes | 9.243 s | 3.449 s |
| Singleton candidates per pass | 1,732 | 1,732 |
| Heldout queries per pass | 2,176 | 2,176 |

The total-time reduction is 62.7%. Policies were interleaved with alternating execution order. Timing includes cold feature computations, copies, reflection normalization and candidate intersections. Index construction, loading and diagram parsing are outside the query timer. Measurements cover a single CPU environment and short diagram perturbations.

## Derived diagrams and move verification

Each variant starts with an R1 insertion, then attempts two rounds of legal R2 insertion and R3 rearrangement. Location selection is seeded. Failed legal-location attempts are skipped. This produced:

- 5,954 R1 insertions.
- 9,431 R2 insertions.
- 4,821 R3 moves.
- 5,954 successful certificate replays, bound to the exact final Jenkins diagram.
- Zero observed invariant mismatches across the four computed feature stages and derived count vectors.

An endpoint-tampering check was rejected. Replay trusts Regina's individual local-move implementation. Histories supply checkable equivalence evidence for each generated variant and its root.

Regina's existing fast simplifier returned 5,889 of 5,954 variants to the known minimum crossing count. The remaining 65 are an initial search benchmark. Exact reference diagrams were recovered in 5,003 cases. Matching crossing count alone does not imply matching diagram. The existing simplifier uses internal randomness, so these diagnostic counts can vary on rerun.

The perturbations contain only one to five successful local moves. Longer, mixed trajectories and independently sourced hard diagrams are needed to evaluate difficult search behavior.

## Immediate changes supported by this run

1. Reuse one Smith normal form for every dihedral modulus. Computing each coloring count independently repeats the same algebra.
2. Remove the modulus-4 entry from a knot fingerprint. All 2,977 counts were four. In general the coloring group of a classical knot is one free factor plus odd-order torsion, so every Fox 4-coloring is constant.
3. Use cost-aware ordering. The experiment found a 2.68× local query improvement at matched candidate results.
4. Route the 576 unresolved knots to stronger finite quandles. The complete collision groups are in results/summary.json. More dihedral moduli can only recover information already present in the computed Smith factors.
5. Train move priorities using the 65 simplification failures, then test on heldout roots and longer trajectories. Preserve the move-replay check for equivalence claims.

## Prior art and research value

Clark, Elhamdadi, Saito and Yeatman already give 26 finite quandles separating this entire 2,977-knot census up to mirror and reversal in *Quandle Colorings of Knots and Applications* (2014), https://arxiv.org/abs/1312.3307. That panel is the strongest direct next baseline for the unresolved buckets.

Burton's *The Next 350 Million Knots* (SoCG 2020), https://doi.org/10.4230/LIPIcs.SoCG.2020.25, already combines large-scale census processing with invariant and topological algorithms. *Learning to Unknot*, https://arxiv.org/abs/2010.16263, provides precedent for learning simplifying move sequences.

Potential research progress would come from lower verified cost at matched discrimination, scaling to higher crossing ranges, or more effective certificate search. These measurements establish a reproducible pilot and a useful engineering change. They do not establish a new complete knot-equivalence algorithm.

## Reproduction

Run the following commands from the extracted source directory.

```bash
python -m pip install -r requirements.txt
python benchmark.py --output results
python recheck.py
```

The raw per-root measurements, derived diagrams, move histories, simplification records and final summary are included. No paid compute was used.
