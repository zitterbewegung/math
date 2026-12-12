# Retrospective quandle witnesses for the 19 remaining ties

After recording the four-table score of 163/182, we scanned the larger catalog already assembled for development against the 19 remaining pairs. All 19 have unequal ordinary quandle-coloring counts, for retrospective coverage of 182/182. This search examined outcomes from the 182-pair panel. The eleven extra first-witness tables have sizes from 12 through 90. The selected witnesses and complete operation tables are in `results.json` and `tables.json`.

For 12a829 and 12a832 the order-40 conjugation quandle gives **680 and 360** colorings. Its target is the first class of size 40 in GAP's `SmallGroup(320,1635)`. The elements are in `AsSSortedList` order and the entry in row `y`, column `x` is the zero-based index of `y^-1 x y`. This group and class size occur in Table B.1 of Clark et al. The freestanding JSON certificate includes the literal braid words, all 1,600 table entries, its convention and the predicted counts. Its direct braid replay enumerates the colors on all five incoming braid strands, pinning one color by transitivity. It returned the same counts in 0.292 s. An independently assembled Wirtinger system with scalar propagation returned those values in 2.14 ms. [Clark et al.](https://arxiv.org/abs/1312.3307)

The scan tried candidate tables by size with deterministic index order and stopped testing each pair after its first difference. It reached 811 connected candidate tables and computed 18,062 endpoint counts in 4.467 s. The timing includes reading the previously generated tables from disk and checking their axioms. Generating the initial GAP files is a separate step. Some candidate tables define isomorphic quandles. Independent scalar replay reproduced all nineteen witnesses in 0.413 s summed over rows. One pair required an order-90 table in this search order, and one used an order-42 table.

```sh
python gaps/quandles/retrospective/replay.py
python gaps/quandles/retrospective/replay.py --certificate gaps/quandles/retrospective/certificate_12a829_12a832.json
python gaps/quandles/retrospective/scan.py /path/to/rig /path/to/generated/classes /tmp/quandle-posthoc
```

The two source directories in the last command are produced by the optional procedure in the parent `README.md`. The original `protocol.json` and four tables still define the fixed catalog used on both fresh cohorts.
