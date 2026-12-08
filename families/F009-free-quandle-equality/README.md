# F009 — Free-quandle expression equality and parallel complexity

Source-limited import of research from November 27–December 4, 2026. See [source inventory](../../sources/quandle-2026-11-27--2026-12-04/README.md) and [prior-art and verification limitations](../../reports/QUANDLE_PRIOR_ART_2026-12-04.md). All statements below are reported historical claims or research questions; none is promoted to an independently verified theorem by this import. The source inventory records historical packages; withheld files are available only in the private review archive.

## QE-001 — Unshared free-quandle equality in P — REPORTED_UNVERIFIED

For signed expression trees over fixed free generators, evaluate in the conjugation quandle of the free group; a paired positive/inverse SLP of linear size gives compressed free-group word equality. Expansion may be exponential; a polynomial-time bound is not a parallel bound.

**Source:** `free_quandle_equality_paper(1).zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-002 — Tree equality NC¹-hard at bounded right depth — REPORTED_UNVERIFIED

Reduce the explicit rank-two free-group word problem using tags c_i=b conjugated by a^i, i=0,1,2; comparison with c_2 encodes word triviality by the free subgroup and cyclic centralizer. The padded token encoding has local constant-depth substitution; recover the exact right-depth-one construction and encoding from the manuscript.

**Source:** `REPORT.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-003 — Logarithmic right nesting in L — REPORTED_UNVERIFIED

Reported deterministic logspace for right depth O(log n), with explicit expansion polynomial in n and a logspace traversal. Check tree encoding and addressing; depth-one subclass corresponds to explicit free-group word equality under the stated reductions.

**Source:** `tree-qeq-parity-investigation.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-004 — Shared exact equality P-complete — REPORTED_UNVERIFIED

DAGs allow shared quandle-operation gates. Reported logspace many-one P-completeness for two fixed free generators; circuit gadget proof must be audited. Earlier PP terminology was a transcription error, not a counting classification.

**Source:** `qmin_complexity_research_2026-11-27.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-005 — Fixed finite-field DAG hardness — REPORTED_UNVERIFIED

Fixed prime p≥5: reported P-completeness for the modular equality problem in the specified matrix-quandle model; check permitted constants and representation. Gadgets for p=5,7,11 were reported.

**Source:** `fixed-prime-modular-DAG-QEQ.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-006 — Fixed finite-quandle classification — REPORTED_UNVERIFIED

For fixed finite quandle and permitted constants generating the effective subquandle, nonsolvable inner group reported equivalent to composable fixed-width NAND simulation; solvable case reported in DET ⊆ NC². Check exact gate and constant hypotheses. S5 example: 21 elements; 1260 coordinates; solvable tests 2442 gates and 2221 comparisons, as reported.

**Source:** `finite-quandle-classification.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-007 — Fixed finite-field tree equality — REPORTED_UNVERIFIED

For fixed odd p and bounded right depth B, reported NC¹-completeness of the stated finite-quandle tree problem; recover p, allowed constants, B and encoding precisely. Do not extrapolate to unbounded free trees.

**Source:** `free_quandle_equality_paper(1).zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-008 — Mixed right-comb equality — REPORTED_UNVERIFIED

Explicit ordered padded inside-out leaf-left signed lists: delete initial self-steps, compare seed and remaining list; reported Θ(n) worst-case sequential symbol access and DLOGTIME-uniform AC⁰ in that encoding. Not arbitrary serialized trees.

**Source:** `ccc-spine-revision.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-009 — Exponential comb representative gap — REPORTED_UNVERIFIED

For the H_k family, reported exact minima k+3 unrestricted leaves and 2^(k+1)+1 comb-spine leaves. Recover definition of H_k and both minimum proofs; no general polynomial-size conversion of original elements into comb representatives.

**Source:** `quandle_representative_bounds.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-010 — Spine and offset subproblems — REPORTED_UNVERIFIED

Reported binary-offset letter tests, polynomial-cap LCP bounds, interval reachability, and fixed/variable spine length bounds; retain distinct encodings and oracle reductions. Five checkers reportedly replayed byte-for-byte in CCC revision.

**Source:** `ccc-spine-revision.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-011 — One-sided filter and exact fallback — REPORTED_UNVERIFIED

Head, stripping, abelian/metabelian, modular and truncated Magnus filters are inequality certificates only. Exact compressed-word fallback required. Earlier practical benchmark did not implement exact fallback; Θ(n) measurements are not worst-case upper bounds for exact equality.

**Source:** `practical_benchmark.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-012 — Unrestricted TREE-QEQ parallel bound — OPEN_GAP

Uniform NC², L, NC¹, LogDCFL membership for unrestricted trees remains unresolved in this archive. P-hardness not established for trees; arbitrary compressed group-word hardness does not transfer automatically.

**Source:** `CLAUDE_TREE_QEQ_RESOLUTION_PROMPT.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-013 — PIT and Magnus reductions — OPEN_GAP

Investigate equivalence to PIT/EquSLP, weighted characteristic-two Magnus automata and compressed LCP, stabilizer circuits, and uniform tree balancing. No verified general polynomial-dimensional automaton or reverse reduction.

**Source:** `treeqeq_research.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-014 — Centralizer and parity obstructions — REPORTED_UNVERIFIED

Fixed parity tests fail; mixed-comb constant-depth LCP extensions need precise promises. Centralizer cancellation and mirror form are useful structural routes, not complete parallel solvers.

**Source:** `centralizer-cancellation-study.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QE-015 — Variable-prime problem — REPORTED_UNVERIFIED

Growing-prime modular equality, explicit cutoff and randomized filtering are separate decision problems. Recover exact encoding and cutoff theorem from sources; a reported numerical cutoff is not universal SEP.

**Source:** `variable-prime-qeq.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.
