# Independent classical knot presentations and polynomial ties

`cases.json` contains 10 positive pairs and 33 negative pairs. Each endpoint is `[strand_count, signed_word]`. A letter `i` represents the Artin generator σᵢ for positive `i`, and `-i` represents its inverse. Close corresponding top and bottom positions, with all strands oriented along the braid. The words in JSON supply the sole input to the decision algorithms. The `expected` field and accompanying provenance are for scoring.

## Positive labels

Use every hyperbolic prime knot with five, six or seven crossings in KnotInfo. For each, take the first listed KnotInfo braid and the separately encoded Rolfsen DT diagram distributed with SnapPy. Spherogram's implementation of Vogel's algorithm turns that diagram into a braid. The second word is computed without the first word or a list of moves between the two. KnotInfo credits Thomas Gittings for these small braid representatives. The two presentations share the published knot label. They have different provenance within that conventional tabulation. They sometimes coincide up to elementary moves such as cyclic shifts. The diagram is published and the word derived from it is computed. [KnotInfo braid provenance](https://knotinfo.org/descriptions/braid_notation.html) · [SnapPy Rolfsen census](https://snappy.computop.org/censuses.html) · [Spherogram braid_word](https://snappy.computop.org/spherogram.html#spherogram.Link.braid_word)

Named tables can choose opposite mirror representatives. For 7₂, 7₃, 7₅ and 7₆ the generator signs of the Vogel word were negated to align the full Jones polynomial with the KnotInfo braid. Each chiral knot in this positive selection has asymmetric Jones polynomial, so the named knot and the Jones convention together fix the mirror ambiguity. Knot 6₃ is fully amphicheiral. All ten are reversible, which removes ambiguity about string orientation. Each record retains its source DT string, mirror adjustment, and KnotInfo symmetry field. [KnotInfo symmetry conventions](https://knotinfo.org/descriptions/symmetry_type.html) · [Sage discussion of presentation conventions](https://doc.sagemath.org/html/en/reference/knots/sage/knots/knotinfo.html)

## Negative labels and selection

Group all prime knots with 3 through 11 crossings by their full normalized Alexander and Jones coefficient vectors in the pinned KnotInfo release. Take every unordered pair of different knots in each group, maintaining the handedness represented in KnotInfo's braid column. This gives 34 pairs including Conway and Kinoshita–Terasaka. Removing that pair, which appears in the earlier 85-case panel, leaves three pairs of maximum crossing number 10 and thirty of maximum crossing number 11. The 33 pairs contain 63 distinct named knots. Selection uses no solver verdicts and excludes additional ties that require mirroring one table representative first. Distinct classifications in the Rolfsen and Hoste–Thistlethwaite tables provide the negative labels. KnotInfo records both names. The table labels are external ground truth. Polynomial equality alone cannot establish them. [KnotInfo naming conventions](https://knotinfo.org/descriptions/name.html) · [Hoste, Thistlethwaite and Weeks, *The First 1,701,936 Knots*](https://pzacad.pitzer.edu/~jhoste/HosteWebPages/downloads/HTW.pdf)

Two of the three ten-crossing examples have particularly accessible prior documentation. Ng describes 10₂₅ and 10₅₆, including a mirror-convention difference in earlier tables. The Knot Atlas lists 8₁₆ as an Alexander and Jones match for 10₁₅₆. [Ng, *Knot and braid invariants from contact homology I*, §8.6](https://msp.org/gt/2005/9-1/gt-v9-n1-p08-s.pdf) · [Knot Atlas, 10₁₅₆](https://www.math.toronto.edu/~drorbn/private/KAtlas/Knots/10.156.html)

## Exact checks

Each polynomial vector is `[lowest_degree, highest_degree, coefficients_in_ascending_degree]`, with internal zeros retained. For Alexander, normalize the lowest power to zero and the value at one to +1. For Jones, use the bracket substitution `t = A^(-4)`, the unknot value 1, and the writhe factor `(-A^3)^(-w)`. `1,1,1` on two strands gives `t + t^3 - t^4`. [KnotInfo Jones conventions](https://knotinfo.org/descriptions/jones_polynomial.html) · [KnotInfo Alexander description](https://knotinfo.org/descriptions/alexander_polynomial.html)

`build_cases.py` reconstructs every submitted endpoint and checks the one-component condition. It compares the full Burau-minor Alexander and full polynomial Temperley–Lieb bracket of each braid against the tabulated vectors. `check_diagrams.py` independently checks all 73 distinct named census diagrams using direct smoothing of the planar diagram for Jones and the graded Euler characteristic of knot Floer homology for Alexander. It allows the conventional mirror when comparing the named census diagram against a KnotInfo label and explicitly checks the chosen handedness adjustment on the positives. Three negative pairs also differ in the Seifert genus computed from the supplied braids by the Floer program. The genus values are 2 and 3 for 11n39/11n45, 3 and 2 for 11n73/11n74, and 2 and 3 for 11n151/11n152. These auxiliary checks are outside the timed solver. [Ozsváth–Szabó program](https://web.math.princeton.edu/~szabo/HFKcalc.html) · [Graded Euler characteristic](https://msp.org/agt/2008/8-2/agt-v8-n2-p01-s.pdf)

## Reproduction

From the bundle root, run the following with Python 3.12. The first script compares regenerated data with the supplied JSON by default. Add `--write` to regenerate the file.

```sh
python -m pip install -r data/requirements.txt
python data/build_cases.py
python data/check_diagrams.py
```

The database package is the versioned CSV snapshot of the KnotInfo spreadsheet. The installed releases of `database-knotinfo`, `snappy-manifolds`, and `spherogram` determine the published words and DT-to-braid conversion used here. [Package provenance](https://github.com/soehms/database_knotinfo) · [KnotInfo database](https://knotinfo.org/)
