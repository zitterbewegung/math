# Nine-crossing holdout

The selection used the first ten nine-crossing prime knots in the pinned KnotInfo table that are hyperbolic and reversible, including fully amphicheiral knots if encountered. The numeric Rolfsen order gives 9₂ through 9₁₁. All ten have symmetry type reversible. The first knot, 9₁, is a torus knot. The rule, names, shift, and common-stabilization search limits were recorded before running the solvers. The twenty braid words, twenty pairs, and ten named knot types are absent from the 55-pair development set.

For each named knot, the first braid comes from KnotInfo’s Gittings braid notation. The second comes from applying Spherogram’s Vogel braid conversion to its Rolfsen DT diagram. For each raw Vogel braid we tested both spatial mirror choices against KnotInfo’s full Jones coefficient vector. Six needed reflection. All ten choices were uniquely determined, and both endpoints matched the tabulated full normalized Jones and Alexander vectors. Reversibility removes the ambiguity of string orientation. Each record saves the original Vogel braid, source DT string, chosen mirror and exact polynomial vectors. The generator retains a row with an ambiguous label if alignment fails. [KnotInfo braid provenance](https://knotinfo.org/descriptions/braid_notation.html) · [Spherogram diagram conversion](https://snappy.computop.org/spherogram.html#spherogram.Link.braid_word)

The ten negative controls pair the first braid for name i with the aligned Vogel braid of the next name, wrapping from 9₁₁ to 9₂. Every such pair differs in both recorded polynomial vectors. These controls measure ordinary rejection of different knots. Hard polynomial collisions are evaluated separately on the 55-pair development set.

## One-second local comparison

| Discovery | Replayed positives | Replayed shifted negatives | Unknown | All-pair discovery total | All-pair median |
|---|---:|---:|---:|---:|---:|
| Preceding local solver | 0/10 | 10/10 | 10 | 8.299 s | 243.0 ms |
| Local portfolio | 9/10 | 10/10 | 1 | 2.851 s | 37.4 ms |

The portfolio returned eight diagram certificates and one stabilized conjugacy certificate on positives. Both arms separated six negatives with quandle counts and four with Alexander polynomials. Portfolio replay took 0.228 s in total with a median of 9.90 ms among nineteen certificates. The preceding solver took 0.126 s to replay its ten certificates. Every decision agreed with the independent table label. The unresolved pair was 9₅. The case order used seed 61583 and the arms alternated execution order. Each decision and its fresh replay had a separate one-second deadline. Import setup was shared and preceded those deadlines. These are single-sweep wall times. The positive stages were being integrated during validation, and the case-selection rule was fixed before outcomes.

## Separate stages

| Method | Positive certificates | Negative certificates | Unresolved |
|---|---:|---:|---:|
| Common stabilized braid conjugacy | 1/10 | 0/10 | 19 |
| Bounded diagram search | 9/10 | 0/10 | 11 |
| External verified marked-hyperbolic comparison | 10/10 | 10/10 | 0 |

The common-stabilization search used the original cut enumeration, one extra height, 600 words per side per level, 256 conjugacy calls and a five-second wall deadline for each search or replay. It certified 9₉ with a single positive stabilization and a verified 22-letter conjugator. A fresh child process replayed the equality with the local Garside implementation. All twenty searches completed within the deadline, with a median 143 ms wall time and 301 ms maximum. The two braid-based and diagram-based positive searches issue equivalence certificates only.

The diagram beam search used six layers, width 16, one step of route slack and growth of one crossing per state transition. Nine positives passed deterministic certificate replay. The missing positive was 9₅. Every shifted negative returned unknown. A second run returned the same certificates and statuses for all twenty pairs. Both diagram runs use the same discovery implementation and checker. Any subsequent parameter search on this holdout is post hoc.

Verified geometric comparison was a separate cross-check of the oriented labels. Discovery and replay both decided all twenty pairs with no mismatches. The aggregate wall times for discovery and replay were 3.84 and 3.79 seconds, respectively, with independent five-second per-pair budgets and imports excluded. The geometric solver ran separately from the local portfolio. Wall times are measured on a shared machine and some independent runs overlapped.

## Reproduce

Use the root containing the sibling directories `forward/` and `recovery/`. For data generation install the pins in `forward/data/requirements.txt`. Sage discovery used Linux, SageMath 10.10 and libbraiding 1.3.2. The geometric control also requires SnapPy 3.3.2 and Spherogram 2.4.1, as in `forward/hyper/environment.yml`. The saved inputs can be used directly without the data-generation packages. The initial command rebuilds and compares every row. Add `--write` to regenerate the saved data.

```sh
python recovery/validation/build.py
python recovery/validation/run_lifts.py
python recovery/run_panel.py --cases recovery/validation/cases.json --out /tmp/nine-crossing-portfolio.jsonl --seconds 1 --compare-local
python recovery/diagram/run_diagrams.py recovery/validation/cases.json /tmp/nine-crossing-diagrams.jsonl --layers 6 --width 16 --slack 1 --growth 1
python forward/hyper/compare.py discover --cases recovery/validation/cases.json --outdir /tmp/nine-crossing-geometry --timeout 5
python forward/hyper/compare.py replay --cases recovery/validation/cases.json --outdir /tmp/nine-crossing-geometry --timeout 5
```
