# Four finite quandle coloring counts

The four operation tables in `tables.json` together distinguish all 12 formerly unresolved development pairs. Each witness was reproduced by directly acting on braid color tuples and counting fixed points. On the 182 new pairs of distinct twelve-crossing knots with tied Jones and Alexander polynomials, the same four tables distinguished 163. Every count on the new panels was independently reproduced from the literal braid words.

| Panel | Distinct pairs separated | Equivalent controls with a spurious separation |
| --- | ---: | ---: |
| Twelve development gaps used for table selection | 12/12 | — |
| First twenty new twelve-crossing negatives and ten new positive controls | 19/20 | 0/10 |
| Remaining twelve-crossing ties | 144/162 | — |

For 12a131 and 12a133 the size-84 table gives 84 and 1,596 colorings. For 12a606 and 12a715 the four counts coincide at 192, 30, 48 and 84. For 12a44 and 12a64 the four counts coincide as well. A matching vector yields `unknown`.

## An unlabeled pair

Install NumPy and run from the project root. The input JSON is `[[strand_count, signed_word], [strand_count, signed_word]]`. The four counts use the literal presentations. Single-component closures are supported.

```sh
python gaps/quandles/panel.py --pair recovery/validation/example_pair.json > /tmp/quandle-result.json
python gaps/quandles/panel.py --pair recovery/validation/example_pair.json --verify /tmp/quandle-result.json
python gaps/quandles/replay.py
python gaps/quandles/panel.py gaps/holdout/cases.json > /tmp/q-holdout.jsonl
python gaps/quandles/replay_panel.py gaps/holdout/cases.json /tmp/q-holdout.jsonl
python gaps/quandles/panel.py gaps/holdout/remaining/cases.json > /tmp/q-remaining.jsonl
python gaps/quandles/replay_panel.py gaps/holdout/remaining/cases.json /tmp/q-remaining.jsonl
```

## Calculation and verification

The table entry `table[y][x]` gives the image of the underarc color `x` under the right translation by the overarc color `y`. Each table passes exhaustive checks of idempotence, bijectivity of the translations, right self-distributivity and transitivity of the translation action. The three quandle axioms give a bijection of colorings across each oriented Reidemeister move. An unequal count proves inequivalence. Transitivity permits pinning one arc to color 0 and multiplying its count by the table order.

The primary counter traverses the Gauss diagram and constructs one equation per crossing. It tries seed sets in order of size until the known overarc and either end of an underpass force all remaining arc colors. It enumerates the seed colors and checks every unused relation. The 24 development endpoints needed three seeds in 18 cases and four in six cases. The color enumeration therefore considers `q^(s−1)` assignments for a table of order `q` and a selected seed set of size `s`. Computing that seed set is a separate combinatorial search. Diagrammatic propagation from seed strands also occurs in work on Wirtinger generating systems. [Blair, Kjuchukova, Velazquez and Villanueva](https://arxiv.org/abs/1705.03108)

The development verifier uses fixed points of the literal braid action on the entire top row, with one color pinned. The independent holdout verifier wires successive braid crossings directly, identifies top and bottom segments by union, and solves those relations with scalar backtracking and early rejection. It does not traverse or canonicalize a Gauss word. The shared table checks and fixed-color reduction apply to both counters. The 240 endpoint/table counts on the first holdout and 1,296 on the remaining pairs all agreed. The full four-table discovery took 0.517 s for the first 30 pairs and 1.679 s for the following 162, excluding imports and table preparation. The scalar replays took 1.383 s and 6.112 s in their respective runs. Timings describe single sweeps on shared hardware.

## Table selection and provenance

| Order | Source | First development witnesses assigned by the selection algorithm |
| ---: | --- | ---: |
| 24 | `SmallQuandle(24,9)` in RiG | 1 |
| 30 | `SmallQuandle(30,3)` in RiG | 7 |
| 48 | First size-48 conjugacy class in GAP `SmallGroup(288,1025)` | 3 |
| 84 | First size-84 conjugacy class in GAP `SmallGroup(1512,779)` | 1 |

We screened 808 connected candidate operation tables in order of size, stopping when the twelve development pairs all had at least one separating table. Some candidates represent isomorphic quandles. Greedy set cover then selected four. Both larger groups and target class sizes occur in Clark, Elhamdadi, Saito and Yeatman's Table B.1. Their 26-quandle suite already distinguishes all 2,977 prime knot types through twelve crossings up to mirror and reversal. This experiment evaluates a smaller development-selected catalog on explicit presentations and measures the gap left by that restriction. The four matrices and their digest in `protocol.json` were fixed before computing the fresh panels. [Clark et al., *Quandle Colorings of Knots and Applications*](https://arxiv.org/abs/1312.3307)

The two small tables are zero-based right translations from RiG, revision `84d321da781e95656eed0cf4cf2ca90d8487865e`. RiG stores the translating element first. The RiG data credit Matías Graña and Leandro Vendramin and are distributed under GPL-2.0-or-later. The accompanying license is in `RiG_LICENSE.txt`. The larger tables use conjugation `y^-1 x y` in the specified GAP classes. [RiG source at the pinned revision](https://github.com/gap-packages/rig/tree/84d321da781e95656eed0cf4cf2ca90d8487865e)

Rebuild the catalog with GAP 4.15.1, SmallGrp 1.5.4 and a checkout of that RiG revision. These optional steps generate all candidate classes and repeat the screen and set selection. They verify the published four tables and twelve witnesses byte-for-value from source data.

```sh
project="$PWD"
work=$(mktemp -d)
git clone https://github.com/gap-packages/rig.git "$work/rig"
git -C "$work/rig" checkout 84d321da781e95656eed0cf4cf2ca90d8487865e
mkdir "$work/classes"
(cd "$work/classes" && gap -A -q -b "$project/gaps/quandles/generate_classes.g")
python gaps/quandles/build_catalog.py "$work/rig" "$work/classes"
```

## Subsequent 19-pair search

A later scan located an ordinary quandle witness for each of the nineteen pairs on which these four tables tied. The resulting witness collection covers 182/182 retrospectively. The data, the separate timing and the order-40 certificate for 12a829 versus 12a832 are in [retrospective/README.md](retrospective/README.md).
