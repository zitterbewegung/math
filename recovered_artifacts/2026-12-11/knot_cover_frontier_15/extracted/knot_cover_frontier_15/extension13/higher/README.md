# Higher-crossing cover-homology checks

For a knot exterior and a positive integer d, the spectrum records the first integral homology of every connected unbranched d-sheeted cover, with one occurrence per conjugacy class of index-d subgroups. Histograms use the Smith invariant factors in divisibility order and one trailing zero per infinite cyclic factor. Equality is checked with multiplicities. Degree one gives the same infinite cyclic group for all knot exteriors. [Regina’s enumeration convention](https://regina-normal.github.io/engine-docs/classregina_1_1GroupPresentation.html)

## Witnesses for a degree lower bound

Each row below has equal spectra at every degree from two through six. At degree seven even the number of connected covers differs. The archive stores full integral homology histograms, the literal DT and planar diagram descriptions, and the names used for external scoring.

| Crossings | Knots | Connected covers at degree seven | Evidence |
|---|---|---:|---|
| 13 | 13a1461, 13n1579 | 13, 20 | `census_witness13.json` |
| 14 | 14n3137, 14n3782 | 22, 26 | `census_witness14.json` |
| 15 | 15a18705, 15a18731 | 28, 24 | `mutant_witness15.json` |

Regina reconstructed a group presentation from each literal DT code, enumerated every index-d subgroup up to conjugacy, and computed its abelianisation. The independent check built an ideal triangulation from each literal PD diagram, enumerated the covers with SnapPy's `low_index` backend, and computed homology on each triangulated cover. Both computations agreed on the complete spectra. The 14-crossing check used different DT presentations of the same catalogue knots from those used by the cumulative census. It provides the alternate calculation for 14n3137. `verify_pair.py --verify FILE` reruns both computations for an individual stored witness. Computation times depend heavily on the group presentation.

The fourteen- and fifteen-crossing examples each show that even classification restricted to that single crossing number requires degree at least seven for these cumulative cover spectra. A single surviving pair suffices for this lower bound. Upper bounds across a finite knot table require complete enumeration over that table. See the separate census data for such results.

## Published mutant groups

Stoimenow lists 4,435 mutant groups at fourteen crossings and 29,050 at fifteen crossings. For each crossing number we tested the first 256 groups, followed by a second panel of 1,536 groups sampled at evenly spaced source positions throughout the remaining list, inclusive of its first and last positions. The second panel was selected after the first panel ended. Every pair within each chosen group entered the comparison. These deliberately selected mutant panels represent 1,792 groups at each crossing number and are distinct from an all-knots census. Stoimenow’s original compilation used volume, Alexander and Jones filtering during mutation discovery. Our cover computations read the supplied knot identifiers and diagrams. [Source and numbering conventions](https://stoimenov.net/stoimeno/homepage/ptab/) · [14-crossing list](https://stoimenov.net/stoimeno/homepage/ptab/14mut.out) · [15-crossing list](https://stoimenov.net/stoimeno/homepage/ptab/15mut.out)

| First unequal cover-homology degree | 14-crossing pairs | 15-crossing pairs |
|---|---:|---:|
| 3 | 6 | 1 |
| 4 | 699 | 689 |
| 5 | 1,682 | 1,895 |
| 6 | 294 | 248 |
| 7 | 2 | 2 |
| All tested pairs | 2,683 | 2,835 |

The two fourteen-crossing mutant pairs that first split at degree seven are 14a1198/14a1380 (source line 4,004) and 14a3482/14a3494 (line 4,119). At fifteen crossings the two are 15a18705/15a18731 (line 21,434) and 15a1956/15a2488 (line 25,392). `panel.json` and `spread_panel.json` freeze the selected names. The two `screen_*.jsonl` and two `spread_*.jsonl` files retain every computed full spectrum. `summarize.py` checks the source rows, endpoint coverage at each degree, first separating degree, and all pair totals against `summary.json`.

The supplemental `literature_pairs.json` covers the seven specially discussed 14-crossing pairs and the corrected pair 15a13571/15a13629 on the cited source page. These pairs have separate status in that source, including three 14-crossing pairs for which the initial candidate mutation was ruled out. Independent full degree-six witnesses are stored for the 14n22185/14n22589 and 15a13571/15a13629 examples.

## Census data and reproduction

SnapPy's `snappy-15-knots==1.2.1` database supplies 46,972 fourteen-crossing knots (19,536 alternating plus 27,436 nonalternating) and 253,293 fifteen-crossing knots (85,263 plus 168,030). The installed `15_knots.sqlite` SHA-256 is `d7c5808aa3b8b2d4af2311695a3538c5c33d4e315272d7b9d3f4b105445420bf`. A source identifier greater than the alternating count maps to that numbered nonalternating knot after subtraction of the alternating count. The two published input list hashes appear in `panel.json`. [Census documentation](https://snappy.computop.org/censuses.html) · [Snapshot provenance](https://pypi.org/project/snappy-15-knots/)

The following commands assume the current directory is this folder. `--source-files` rebuilds the frozen names from local copies of the two original text downloads. Each `--screen` command recreates its panel output. A stopped spread job can continue with `--resume` and finishes by restoring the frozen order.

```sh
python -m pip install regina==7.4.1 snappy==3.3.2 spherogram==2.4.1 low-index==1.3 snappy-manifolds==1.4 snappy-15-knots==1.2.1
python mutant_screen.py --source-files 14mut.out 15mut.out
python spread.py --source-files 14mut.out 15mut.out
python mutant_screen.py --screen 14
python mutant_screen.py --screen 15
python spread.py --screen 14
python spread.py --screen 15
python summarize.py
python mutant_screen.py --literature
python verify_pair.py --verify census_witness13.json
python verify_pair.py --verify census_witness14.json
python verify_pair.py --verify mutant_witness15.json
```

The additional `low_index_audit.py` audit computes full spectra from literal planar diagrams in bounded subprocesses, one knot per subprocess. Its `--pairs` option accepts a JSON list of pairs of knot names, and `--degrees` selects the cover degrees. The actual enumeration worker sees only the diagram and degrees. Each complete record in `low_index/` retains the input PD and all computed spectra. A timeout leaves the knot pending. Subsequent runs can reuse complete records. `compare_low_index.py` compares them with the cumulative census checkpoint using the original knot identifiers. The optional checkpoint path can be supplied with `--checkpoint`.

All 26 distinct endpoints in the 13 cumulative-through-fourteen candidate pairs surviving degree six underwent an independent, complete check from degree two through seven. All 156 full homology histograms agreed between the PD/low_index calculation and the cumulative census checkpoint. The exact totals appear in `cumulative14_replay.json`.

```sh
python compare_low_index.py --pairs ../census/higher/ties_d6_through14.json --degrees 2 3 4 5 6 7
```

The frozen independent PD audit contains 58 distinct knot diagrams, and all 348 full histograms from degrees two through seven match the cumulative reference. The extra through-fifteen panel contains all seven members of the largest two collision buckets and 16 members of eight two-knot buckets drawn with seed 15070028. All 23 endpoints and all ten buckets passed. The targeted set of five pairs with equal degree-seven cover counts yielded complete PD-based H1 verification for four pairs. The remaining pair, 15a10810/15a10813, is recorded separately in `frozen_status.json`. The combined release-level audit used other independent calculations to check that pair as well. `priority15_replay.json` and `equal_count15_replay.json` give this auditor's completed comparisons. Its workloads stopped at the release checkpoint.

```sh
python audit_buckets.py priority15.json
python audit_buckets.py equal_count15_completed.json
```
