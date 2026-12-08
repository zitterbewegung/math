# F013 — Geometric characterizations and metric rigidity of free quandles

Source-limited import of research from November 27–December 4, 2026. See [source inventory](../../sources/quandle-2026-11-27--2026-12-04/README.md) and [prior-art and verification limitations](../../reports/QUANDLE_PRIOR_ART_2026-12-04.md). All statements below are reported historical claims or research questions; none is promoted to an independently verified theorem by this import. The source inventory records historical packages; withheld files are available only in the private review archive.

## QG-001 — Cayley-tree axes — REPORTED_UNVERIFIED

For q=uau⁻¹, axis A_q={ua^k:k∈Z}; axes identify free-quandle elements with positive basis-oriented axes; distinct axes intersect in at most one vertex, with translation length τ(s⁻¹t)=2+2D for distinct axes in the stated Cayley metric. Check signs and rank conditions.

**Source:** `geometric_free_quandles_displacement.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-002 — Bass–Serre tree characterization — REPORTED_UNVERIFIED

Candidate characterization of Inn(Q) action on a tree with trivial edge stabilizers, cyclic quandle-point stabilizers and generation; manuscript audit reports removing one redundant condition. Recover exact hypotheses, rank-one exclusion, vertex stabilizer scope and proof.

**Source:** `main.tex` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-003 — Basis-dependent metric and displacement — REPORTED_UNVERIFIED

Define d_X as half incidence-tree distance between relevant vertices; nontrivial powers of vertex stabilizer move incident edges, yielding displacement and orbit formulas. Check exact Lean definitions and axioms; no replay.

**Source:** `Displacement.lean` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-004 — Orbit identities — REPORTED_UNVERIFIED

Reported Fix(R_t^k)={t} for nonzero k and infinite equidistant nontrivial orbits in the metric, with stated rank assumptions. Orbit.lean is archived, not independently replayed.

**Source:** `Orbit.lean` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-005 — Metric rigidity and reconstruction — REPORTED_UNVERIFIED

Reported quandle metric isometry subgroup Aut_iso(FQ_n,d_X)≅F_n⋊S_n, and reconstruction by distance-one maximal cliques/stars. Distinguish all metric isometries from quandle automorphisms preserving the metric, and verify infinite-rank hypotheses.

**Source:** `geometric_free_quandles_displacement.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-006 — Free products of cyclic groups and subquandles — REPORTED_UNVERIFIED

Generalization to free products of cyclic groups and subquandle geometry: recover exact stabilizer, torsion, embedding and metric hypotheses from manuscript. No novelty assertion.

**Source:** `main.tex` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-007 — Extensions beyond free quandles — OPEN_GAP

Metric/displacement converse, nonfree tree-action classification, knot/link geometric invariants, embedding rigidity, nontrivial edge stabilizers, and quantitative subgroup separation connection to SEP. No general theorem established.

**Source:** `Pasted text(5).txt` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QG-008 — Manuscript and formalization readiness — OPEN_GAP

JKTR draft requires journal class/bst, proof mapping, pinned Lean/Mathlib and kernel replay, and human review. Source audit says official files and Lean unavailable; no verified manuscript-wide claim.

**Source:** `journal_build.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.
