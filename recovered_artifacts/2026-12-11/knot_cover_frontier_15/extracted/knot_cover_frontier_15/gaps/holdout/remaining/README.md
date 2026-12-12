# Complete extension of the twelve-crossing tie census

At 2026-11-28 02:35:44 UTC the extension protocol recorded every remaining pair from the earlier ordered enumeration. Concatenating the 20 original negatives and this 162-pair extension gives all 182 unordered pairs of distinct twelve-crossing prime knots with identical full normalized Alexander and Jones vectors, using each KnotInfo representative's tabulated handedness. The 162 include every entry in positions 21 through 182, independently of previous solver hits, timings, word lengths, or search limits. This extension was commissioned after the first panel was created.

| Input property | Count |
|---|---:|
| Alternating pairs | 86 |
| Nonalternating pairs | 76 |
| Different knot names and literal braid words | 281 each |
| Different joint polynomial vectors | 134 |
| Knot names shared with the first 20 negative pairs | 0 |
| Maximum number of strands in an input braid | 6 |
| Maximum number of signed generators in an input word | 17 |

`cases.json` contains all literal braids, full normalized tabulated vectors and provenance. SHA-256 is `cc94a1bc2b1978fb231b1601aab7e6695454a7580dc4c42683058de96fec11ca`. The first braid notation listed for each named knot is used unchanged. Each of the 324 endpoint occurrences passed direct exact Alexander and Jones checks. `polynomial_audit.json` records both computed vectors per pair, and `summary.json` records counts and checksums. Repeated literal words are cached when computing exact polynomials.

The parent [selection and normalization notes](../README.md) give the definitions, snapshot pins, mathematical algorithms, and sources. The negative ground truth is the classification of the distinct knot types in the census. Solver code should receive only the two literal braid words with their strand counts. [KnotInfo](https://knotinfo.org/) · [classification of the census](https://doi.org/10.1007/BF03025227)

To compare all generated records with the saved evidence, run the following from the extracted project root. Adding `--write` regenerates the cases, polynomial audit, and summary.

```sh
python -m pip install -r forward/data/requirements.txt
python gaps/holdout/remaining/rebuild.py
```
