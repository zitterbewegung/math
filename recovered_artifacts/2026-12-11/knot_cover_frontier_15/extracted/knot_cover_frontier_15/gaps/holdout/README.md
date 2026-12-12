# Fresh polynomial-tied negatives and independent equivalent controls

The fixed holdout contains 20 distinct pairs of twelve-crossing prime knots with identical full Alexander and Jones polynomials and ten equivalent nine-crossing pairs. There are 47 different named knots and 57 different literal braids. No endpoint word or knot name occurs in either the 55-pair development panel or the preceding nine-crossing validation panel. The original project previously included a one-step diagram-collision audit of the entire census through twelve crossings, so “fresh” describes these selected pair comparisons and the frozen choice of inputs. See [the earlier audit](../../recovery/README.md).

The selection rule in `protocol.json` carries the UTC timestamp 2026-11-28 02:31:31. The file was written at 02:31:42, before the census extraction at 02:32:36. The verified `cases.json` was released for solver evaluation at 02:32:44 UTC. Its SHA-256 is `e2e396f33f40904dc81d00f79bedb09ce64960caad2e6c72f869b332cf243b58`. Only each row's `pair` belongs at the classifier boundary. Names, catalogue vectors and expected verdicts are for input construction, auditing and scoring.

## Negative selection

The pinned KnotInfo CSV provides 2,176 twelve-crossing prime entries. We retained the catalogue handedness for every name and grouped all entries by their two full integer coefficient vectors. This yields 182 distinct-name unordered pairs, with 106 alternating–alternating pairs and 76 nonalternating–nonalternating pairs. The pair order puts alternating knots first and uses numeric suffixes within each series. The first 20 are all alternating; a triple of knots contributes three pairwise comparisons. Reported coverage on this holdout represents that structured subset. `selection.json` includes the full ordered list of 182, the twenty chosen pairs, the ten positive names, the snapshot checksum and the prior-panel overlap check. Distinct labels derive from the knot census. [KnotInfo database](https://knotinfo.org/) · [Hoste, Thistlethwaite and Weeks](https://doi.org/10.1007/BF03025227) · [versioned CSV snapshot](https://github.com/soehms/database_knotinfo)

## Positive controls

The ten controls are the first eligible nine-crossing hyperbolic, reversible or fully amphicheiral knots absent from both previous panels. These are 9₁₂ through 9₂₁. The first braid comes from KnotInfo. The second is derived by Spherogram's Vogel conversion from the separately encoded Rolfsen diagram. The full Jones vector chooses a unique agreement between the diagram's two possible mirror conventions in every case. Seven need reflection. All ten source rows have symmetry type reversible, so orientation along the knot does not introduce a label ambiguity. The generator retains the original Vogel word, DT string, symmetry and mirror decision for each pair. [KnotInfo braid source](https://knotinfo.org/descriptions/braid_notation.html) · [symmetry definitions](https://knotinfo.org/descriptions/symmetry_type.html) · [Spherogram braid conversion](https://snappy.computop.org/spherogram.html#spherogram.Link.braid_word)

## Exact checks

Each stored polynomial is a vector `[lowest_exponent, highest_exponent, c_low, ..., c_high]`, retaining internal zeros. For Alexander, the lowest exponent is shifted to zero and the sign is fixed by Δ(1) = 1. The Jones convention uses the unknot value one and the substitution t = A⁻⁴. The two braid endpoints of each pair were individually recomputed by the existing Burau-minor Alexander and integer bracket-transfer Jones implementations. All 60 endpoint occurrences matched both catalogue vectors. The full word-based results appear in `polynomial_audit.json`. A separate audit used the 47 named census diagrams, a direct smoothing Jones state sum and the graded Euler characteristic of knot Floer homology. Every diagram matched its reference Alexander vector and its Jones vector up to the conventional mirror choice. Its complete vectors appear in `census_audit.json`. [Jones conventions and reflection](https://knotinfo.org/descriptions/jones_polynomial.html) · [Alexander conventions](https://knotinfo.org/descriptions/alexander_polynomial.html) · [Spherogram](https://snappy.computop.org/spherogram.html)

From the extracted project root, install the existing pinned requirements. The default mode regenerates the data and compares them byte for byte with the archived records. To recreate the four JSON outputs, add `--write` to both Python commands.

```sh
python -m pip install -r forward/data/requirements.txt
python gaps/holdout/build.py
python gaps/holdout/census_audit.py
```
