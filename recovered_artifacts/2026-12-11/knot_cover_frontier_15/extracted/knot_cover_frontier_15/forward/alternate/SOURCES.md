# Published braid presentations

## Twelve exchange-move presentations

`published_four_braids.json` contains every row with at most eight crossings from section 5, page 318 of Reiko Shinjo and Alexander Stoimenow, *Exchange moves and non-conjugate braid representatives of knots*, Nagoya Math. J. 240 (2020), 298–321. Each row pairs their printed four-braid `shinjo_stoimenow` with the Gittings minimum braid `katlas` on the corresponding Knot Atlas page. The paper chooses four-braids admitting an exchange move and specifies Rolfsen knot types up to mirroring. Both word fields preserve the printed generator order and signs. A positive integer denotes an Artin generator and a negative integer its inverse. [Paper, section 5](https://doi.org/10.1017/nmj.2019.10) · [Knot Atlas braid data and credits](https://katlas.org/wiki/Printable_Manual)

The Knot Atlas source for each row is `https://katlas.org/wiki/` followed by the `knot` identifier, for example `7_7`. Those twelve pages give the symmetry type “Reversible”, so either orientation of the knot represents the same oriented type. To determine handedness, `verify_published.py` computes the normalized Kauffman bracket at A = 2 for the Atlas word, the printed exchange word, and its reflection obtained by negating every letter in place. Exactly one of the two values matches the Atlas value for every row. The published identification supplies the knot type up to mirroring, and the unequal value rules out the other choice. A frontier computation and an explicit smoothing sum agree exactly. Minimal-strand writhe agrees after alignment as a further check. The sign is negative for 7_4, 8_8 and 8_13 and positive for the other nine. [Example of braid and symmetry data](https://katlas.org/wiki/7_7)

`exchange_benchmark.json` contains the twelve aligned pairs used in the main benchmark. The initial words undergo no cyclic cuts or braid substitutions in preparing these inputs. The section 5 table was published separately from Gittings' minimum braid table. The two collections of knot labels refer to the same Rolfsen classification. KnotInfo credits Gittings for its usual low-crossing braid notation too. [KnotInfo braid notation and sources](https://linkinfo.knotinfo.org/descriptions/braid_notation.html)

## Diagnostic selected by direct equality

`atlas_stoimenow_through8.json` contains the 35 prime knots from 3 through 8 crossings in the two listed sources. The `katlas` field contains the Gittings braid returned by `BR[K]` on each knot's Knot Atlas page. The `stoimenow` field contains the signed word on the corresponding line of Stoimenow's `braid.out` table. The author describes these words as minimal-strand representatives and explicitly leaves mirroring unspecified. These are separately published words. The sources establish no general independence of their development histories. [Data table](https://stoimenov.net/stoimeno/homepage/ptab/braid.out) · [Author's conventions](https://stoimenov.net/stoimeno/homepage/ptab/)

`screen_stoimenow.py` tries each Stoimenow word as printed and with all signs flipped. It counts identical words separately and compares the Garside forms of the remaining pairs with zero cyclic shifts. Eight identifiers have literally identical words after one of these sign choices. Only 8_12 gives different words with equal direct normal forms. The two **printed** words for 8_12 match without a sign flip. Three legitimate distant commutations give an additional short proof. First swap the middle −1 with −3 in the Atlas word, then move the first 4 left across 2 and −1. [Atlas 8_12](https://katlas.org/wiki/8_12) · [Stoimenow 8_12, row 26](https://stoimenov.net/stoimeno/homepage/ptab/braid.out)

`case_study_8_12.json` contains this single outcome-selected diagnostic. It has its own 7-repeat measurement in `results/case_study_8_12_results.jsonl`. It contributes no row to the 55-case benchmark. The survey of 35 tests only group-word equality. In particular it does not assign oriented-knot-equivalence labels to unresolved pairs, including the negative-amphicheiral, noninvertible 8_17. [Atlas 8_17 symmetry](https://katlas.org/wiki/8_17)

Run these commands from the project directory. The timed benchmark uses a fresh worker for each discovery and replay and clears the Garside pair-weight cache. Each timed stage excludes process startup.

```bash
python alternate/verify_published.py
python alternate/screen_stoimenow.py
python benchmark.py --cases alternate/case_study_8_12.json --repeats 7 --seconds 1 --limit 1000
```
