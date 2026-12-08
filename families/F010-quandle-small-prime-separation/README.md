# F010 — Small-prime separation and number theory

Source-limited import of research from November 27–December 4, 2026. See [source inventory](../../sources/quandle-2026-11-27--2026-12-04/README.md) and [prior-art and verification limitations](../../reports/QUANDLE_PRIOR_ART_2026-12-04.md). All statements below are reported historical claims or research questions; none is promoted to an independently verified theorem by this import. The source inventory records historical packages; withheld files are available only in the private review archive.

## QS-001 — Original small-prime separation conjecture — CONJECTURE

For distinct size-n free-quandle trees in the specified fixed Sanov/transvection representation, is there an odd prime p≤poly(n) separating them? Distinguish fixed parameter from a chosen assignment and rank-three certificates.

**Source:** `CLAUDE_TREE_QEQ_RESOLUTION_PROMPT.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-002 — Bounded SEP decision upper bound — REPORTED_UNVERIFIED

For trees with unary prime bound, reported LogDCFL (hence NC²); DAG predicate depends on exact encoding and witnesses. Do not identify this with exact equality or a PP counting problem.

**Source:** `free_quandle_equality_paper(1).zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-003 — Signed comb prime bounds — REPORTED_UNVERIFIED

Varying Sanov parameter τ: historical bound p=O((k² log k)^5) for unequal depth-k signed combs; sparse-pair results. Preserve exact hypotheses and certificate family. Checkpoint 3 originals not recovered.

**Source:** `HANDOFF_SEP_4.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-004 — All mixed leaf-left signed combs triangular SL3 — REPORTED_UNVERIFIED

Checkpoint 4 claims for every prime p>100(N+1) some upper triangular SL3(F_p) assignment separates any distinct pair of normalized mixed signed right comb values of maximum step length N; hence some prime below 200(N+1). Parameters chosen for the pair; not fixed SL2.

**Source:** `separation_checkpoint4.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-005 — One-switch triangular bound — REPORTED_UNVERIFIED

Start at a, L≥1 signed steps with left leaf b then M≥0 with left leaf a; distinct descriptions as normalized in source, N=max(L+M,L′+M′). Reported every prime p>6N+9 admits separating triangular SL3 assignment. Common-core version depends on suffix length.

**Source:** `HANDOFF_SEP_4.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-006 — Triangular visibility and obstruction — REPORTED_UNVERIFIED

For fixed d, pairs distinguishable generically in triangular GL_d in characteristic zero reportedly admit p=O_d(n+1); words in the derived series obstruct a universal triangular certificate. One-fork regression reportedly agrees on triangular SL3 but differs in nontriangular SL2.

**Source:** `quandle-two-regressions.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-007 — Arithmetic restricted cases — REPORTED_UNVERIFIED

Fixed-width changed positions, fixed L under stated growth restriction, common-core prime-square SL2 and dual-number SL4 witnesses, and balanced-prefix ordinary SL2 cutoff are separate results; not universal fixed-τ SEP.

**Source:** `separation_checkpoint4.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-008 — Balanced changes collision and census — REPORTED_UNVERIFIED

Four balanced changes + at {2,7}, − at {3,6} collide mod 59 despite distinct residues. Reported historical maximum through positions 40000 and Fermat-factor/first-change rules; distinguish finite evidence from uniform growth.

**Source:** `CLAUDE_QUANDLE_MANUSCRIPT_HANDOFF.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-009 — Corrected lacomp finite census — REPORTED_UNVERIFIED

Checkpoint 4 reports maximum least prime 17 over 22072 triples for L≤5,2≤M≤5; 11 over 7192 triples with a_M=0; 23 over 5013300 triples for L≤8,2≤M≤8. No sign symmetries removed. This is the arithmetic predicate, not all mixed trees.

**Source:** `HANDOFF_SEP_4.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-010 — Mixed-comb finite sweeps — REPORTED_UNVERIFIED

Reported triangular sweeps: 21846 normalized combs through depth 7 at p=11 and 349526 through depth 9 at p=17; coordinate and suffix checks as documented, not replayed here.

**Source:** `separation_checkpoint4.zip` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-011 — Primorial circuit lower-bound route obstruction — REPORTED_UNVERIFIED

Checkpoint 4 cites arXiv:2610.28338 Theorem 1.2 claiming B^{o(1)} arithmetic circuits for some positive multiple of B!, undermining universal polynomial lower bounds for all nonzero multiples of B#. Full external proof not checked here.

**Source:** `HANDOFF_SEP_4.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.

## QS-012 — Genuinely branching prime separation — OPEN_GAP

Fork-pair and metabelian-congruent census (3278 pairs at ≤9 leaves reported) motivates a proof beyond combs. No universal polynomial prime cutoff or superpolynomial family established. Four-change arithmetic cutoff remains a separate gap.

**Source:** `CLAUDE_TREE_QEQ_RESOLUTION_PROMPT.md` (listed in source inventory; consult publication status). **Proof status:** no independent complete proof or kernel replay performed in this import. **Dependencies:** not audited; recorded as unknown.
