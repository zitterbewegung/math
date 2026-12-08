# F011 — Braid equality, folds and reductions

Source-limited import of research from November 27–December 4, 2026. See [source inventory](../../sources/quandle-2026-11-27--2026-12-04/README.md) and [prior-art and verification limitations](../../reports/QUANDLE_PRIOR_ART_2026-12-04.md). All statements below are reported historical claims or research questions; none is promoted to an independently verified theorem by this import. The source inventory records historical packages; withheld files are available only in the private review archive.

## QB-001 — Faithful Artin tuple criterion — REPORTED_UNVERIFIED

The signed switch R(x,y)=(y,x▷y), R⁻¹(x,y)=(y◁x,x), gives an ordered tuple. Equality of all endpoint free-quandle values characterizes equality of marked braids by the faithful Artin action; DAG size polynomial. This does not characterize Markov closure equivalence.

**Source:** `braid-tree-qeq-research.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-002 — Generator fold counterexample — REPORTED_UNVERIFIED

Compare a and (((((a◁c)▷b)◁a)▷c)◁b), unequal in FQ(a,b,c) but equal after identifying any pair of generators, with w=[ab⁻¹,bc⁻¹] in the reported convention. Smallest total-leaf census reported; no general fold equality certificate.

**Source:** `quandle-two-regressions.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-003 — Two folded tuples on B3 — REPORTED_UNVERIFIED

For full ordered B3 endpoint tuples, folds a=b and b=c imply same Burau matrix by spanning the module (e1,e3 and fixed all-ones vector); classical B3 faithfulness yields braid equality. Not a theorem about a single free term.

**Source:** `quandle-two-regressions.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-004 — B4 folding via reported faithfulness — REPORTED_UNVERIFIED

Two distinct generator-pair folds reported sufficient for full ordered tuples by Burau submodule spanning and cited B4 faithfulness preprint arXiv:2607.05283v2; verify the theorem, conventions and hypotheses before relying on the B4 conclusion.

**Source:** `quandle-folds-opus-prompt.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-005 — B5 negative control — REPORTED_UNVERIFIED

Bigelow braid reported to pass all Burau folds but be distinguished by exact quandle folds. Linear tests and exact quandle tests differ; no general B5 two-fold theorem.

**Source:** `quandle-two-regressions.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-006 — Braid-to-comb reductions — REPORTED_UNVERIFIED

Explicit marked braids: reported polynomially many positive comb comparisons via logspace-uniform TC¹ preprocessing; fixed strand index L, polylogarithmic index uniform AC¹. B3 has signed linear-size binary comb encoding; extensions to B3 conjugacy and oriented three-braid knot closures via polynomial truth-table reductions.

**Source:** `braid-tree-qeq-research.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-007 — Endpoint expansion barrier and restricted families — REPORTED_UNVERIFIED

Reported exponential minimum unshared endpoint trees for powers of a four-crossing three-braid block, including among conjugate unknot presentations; positive permutation braids and fixed supplied laminar interval-twist layers have polynomial explicit endpoint trees.

**Source:** `braid-tree-qeq-research.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-008 — Garside and coordinate decision routes — REPORTED_UNVERIFIED

Historical Garside degrees, prefix tests, marker endpoint and bounded matrix grid checks. Fixed strand and representation restrictions are essential; no new general braid complexity classification asserted here.

**Source:** `braid_decision_audit.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QB-009 — General braid and knot equivalence bridge — OPEN_GAP

General polynomial-size TREE-QEQ reductions with useful uniform parallel bounds, equality of closed braids under Markov moves, and general braid-fold completeness remain open project targets; no claim to solve knot recognition.

**Source:** `Pasted text(4).txt` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.
