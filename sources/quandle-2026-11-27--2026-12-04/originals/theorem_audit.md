# Proof audit
All proofs are ordinary mathematical arguments, not independently human-reviewed or machine-checked.

- Axes: standard centralizer and cyclic reduction argument; verified on bounded examples.
- Tree-action criterion: strengthened by removing condition 3. Killing the selected free factors leaves the other vertex factors and free graph factor, so generation forces these trivial. Infinite rank permitted. Rank one excluded.
- Metric: half incidence-tree distance, basis dependent.
- Orbit identity: nontrivial powers move every incident edge. Bounded Python checks passed.
- Rigidity: maximal cliques identify full stars, including infinite rank. Rank two uses classical Nielsen theorem; reference needs pinpoint verification.
- Reconstruction: metric determines tree and rank, not operation on the same set. Inverting all generators induces an anti-quandle isometry.
- Mixed cyclic factors: finite factors act elliptically; no claim of hyperbolic axes. Factor orders recovered from degrees. Presentation proof uses action of cyclic free product.
- Subquandles: orbit representatives give basis by subgroup tree action; established freeness credited. Saturation follows by absence of other nontrivial vertex stabilizers.
