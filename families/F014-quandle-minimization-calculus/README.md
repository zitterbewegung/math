# F014 — Quandle minimization, lambda calculus and algebraic models

Source-limited import of research from November 27–December 4, 2026. See [source inventory](../../sources/quandle-2026-11-27--2026-12-04/README.md) and [prior-art and verification limitations](../../reports/QUANDLE_PRIOR_ART_2026-12-04.md). All statements below are reported historical claims or research questions; none is promoted to an independently verified theorem by this import. The source inventory records historical packages; withheld files are available only in the private review archive.

## QM-001 — Tree and DAG QMIN upper bounds — REPORTED_UNVERIFIED

Decision QMIN asks for equivalent expression of size≤k under matching tree or DAG cost. Reported in NP and parameterized 2^O(k log(k+1)) poly(n) via enumeration and exact QEQ; encoding and size bound need audit. Unrestricted NP-hardness not proved.

**Source:** `qmin_complexity_research_2026-11-27.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-002 — DAG threshold-one P-completeness — REPORTED_UNVERIFIED

Reported reduction s≡t iff QMIN((z▷s)◁t)=1 for fresh z under precise free-algebra encoding; shared two-generator gadget and threshold-one proof archived. Tree version not claimed P-complete.

**Source:** `qmin_complexity_research_2026-11-27.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-003 — Alexander support lower bound — REPORTED_UNVERIFIED

Under stated tree-node cost, reported QMIN(t)≥2|supp Φ(t)|−1, e.g. (a▷b)▷c with coefficients T²,T(1−T),1−T gives minimum five. This is a lower bound, not a general minimization algorithm.

**Source:** `qmin_qeq_round2_report.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-004 — Quandle lambda calculus — REPORTED_UNVERIFIED

Separate forward and inverse type constructors, free-quandle canonicalization for exact type equality; reported 71 Python checks and 71 Lean declarations; metatheorems partly conditional. Arrow transport equation reportedly breaks subject reduction; unrestricted distributivity expansion can loop/be nonconfluent.

**Source:** `quandle_lambda_research_2026-11-27.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-005 — Higher-order rack action and evaluation obstruction — REPORTED_UNVERIFIED

Conjugation lift to functions reported type-preserving by elaboration; unrestricted componentwise evaluation forces trivial quandle or constant-action rack. Frame-indexed type/application proposed; full operational semantics and novelty unsettled.

**Source:** `quandle_lambda_research_2026-11-27.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-006 — Initialized Boolean braid circuits — REPORTED_UNVERIFIED

Typed/initialized braid-wire simulations and Yang–Baxter circuit reductions studied; distinguish fixed initialized wires from full faithful braid identity, and affine gate/depth results from arbitrary braid complexity.

**Source:** `quandle-braid-build-kit.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QM-007 — Monoids, groupoids and quantitative separation — OPEN_GAP

Investigate translation semigroups, action groupoids, groupoid completions, displacement and subgroup separability as unifying models. A quandle need not be an associative monoid; any useful computational transfer needs a faithful, size-controlled reduction. No new classification asserted.

**Source:** `CLAUDE_QUANDLE_MANUSCRIPT_HANDOFF.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.
