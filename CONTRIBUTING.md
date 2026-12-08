# Contributing, verification, and claim lifecycle

1. A claim gets a stable family-prefixed ID (`PS-*`, `CV-*`, ...), exact
   quantifiers and hypotheses, and a source link/filename and date if known.
2. Assign `PROVED` only after a full proof is placed in `preprints/` or the
   appropriate family ledger. Computational checks alone use
   `COMPUTATIONAL_EVIDENCE`. Never infer an independent proof from a chat label.
3. Supply a counterexample and exact scope when marking `FAILED_DISPROVED`.
4. Record novelty and precedence separately from correctness. Cite the
   literature, including later concurrent results.
5. Add Lean only after checking toolchain, dependencies, unsolved goals,
   nonstandard axioms, and kernel replay. Empty formalization inventories
   should stay empty rather than claiming verification.
6. Add changes to `history.md`; preserve superseded or withdrawn claims with
   an explicit notice. Prefer new claims over silently strengthening old ones.
7. Preserve original inputs under `sources/` without editing. If a source is
   not available, give its title and explicitly say full text was not inspected.

This project has no automatically asserted priority, publication, peer-review,
or endorsement status.

## Repeatable ingestion

Source material → Claim extraction → Deduplication → Mathematical audit →
Dependency registration → Prior-art assessment → Manuscript or proof artifact →
Validation → Git commit.

1. Preserve the source bytes under `sources/`, with origin, date, access limits,
   redistribution context and SHA-256. Accept chat transcripts, Claude handoffs,
   Codex findings, manuscripts, formal files and computational certificates.
   Inspect for secrets and unrelated private information before staging.
2. Compare exact statements and hypotheses against existing claim IDs. Reuse an
   ID only for the same claim; record corrections and supersession explicitly.
3. Extract definitions, quantifiers and proof text where present. Unknown fields
   remain explicitly missing. A statement reference is not evidence of a proof.
4. Register claim dependencies in `metadata/claims.json`; use `null` when unknown,
   `[]` only when no local claim dependency is needed. Check for cycles.
5. Preserve bibliography and investigate prior art before introducing novelty
   claims. Mathematical status and attribution are independent fields.
6. Place written proofs in `preprints/` and computational code/certificates in
   `computations/`. Pin Lean/Mathlib before formal replay; record axioms and
   tool output. `FORMALLY_VERIFIED` requires actual replay and an extension of
   the catalogue checker to validate that replay configuration.
7. Update family ledgers, catalogue, source manifest and `history.md`; run
   `bash scripts/publish_to_github.sh check`. Keep old source bytes and failed
   approaches. A correction never erases the earlier version.
8. Commit locally. Draft any outward-facing text for review. Branch push and
   PR publication each wait for separate explicit user authorization.

Current references to exact statements, definitions and limitations point to
canonical manuscript sections for proved claims and family ledgers for missing
or reported claims. `legacy_status` preserves the imported status vocabulary.
