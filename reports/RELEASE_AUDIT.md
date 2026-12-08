# Initial release audit — 2026-11-30

## Repository and preservation

Target: https://github.com/zitterbewegung/dabook, base `main` at
`fab2e1546afd14b0263ad8d924f94008f70e859b`.
The remote also has `archive/research-families-2026-11-25` at
`a220b19cd97a5687a6e3a6206ea824ad7dea0447` and a PR 1 Git ref.
This release is a new branch, `archive/dabook-initial-research-release`.
No existing branch or history was rewritten. The Apache-2.0 LICENSE is unchanged;
the original README is preserved in `sources/remote-main-README.md`. The existing
LaTeX ignore rules are retained with Python cache rules appended.

The ZIP was safely extracted after checking member paths. Its 129 entries include
Git internals; the 35 non-Git files are preserved byte-for-byte under
`sources/archive-2026-11-26/`. `metadata/source-manifest.json` records their hashes
and the ZIP hash. The four imported commits ending at `74c67c1` are retained as
merge ancestry. Both canonical primary sources remain byte-identical to the ZIP.
The snapshot's publishing script is historical; use only the root `scripts/`
version for maintenance. No credentials or local Git configuration are imported.

## Mathematical audit

Forty IDs and eight family IDs are retained. Eight claims have inspectable written
proofs, one has a counterexample, fourteen are reported/unverified, fourteen are
open gaps, two are conjectures and one is reported computational evidence.
No checked Lean sources or certificates exist; formalization is pending.
The proof labels describe local written proofs, not refereeing or novelty.

The F001 algebraic proofs and F002 convex-boundary/counting arguments were
inspected. PS-010 previously called the vertical section a straight affine line;
it is the parabola `(t,c-t,t(c-t))`, isomorphic to the affine line. The statement
and proof now make that distinction. CV-003 explicitly requires integer witness
multiplicities. `FAILED_DISPROVED` becomes `DISPROVED`; inherited
`EXTERNAL_RESULT` entries become `REPORTED_UNVERIFIED` with external attribution.
The original labels survive in the snapshot and `legacy_status` metadata.

PS-005 still disproves the unrestricted cubic bound by a singleton. Ordered
parameter counts, diagonal corrections and vertical geometric lines remain
separate. The central report is verbatim and truncated in Section 19.8. Its
historical labels do not upgrade the catalogue. Missing full transcripts,
fixed-ratio predicates, global geometric closure arguments and ECDLP certificates
remain explicit. DV-005 seed values cannot be reproduced without their missing
predicate, scripts and data. No Erdős problem is asserted solved.

## Organization and attribution

Inspected the current openai/math README, CONTENTS and Lean README via GitHub raw
sources on 2026-11-30. Adopted family/discipline index, manuscript source and build
notes, formalization inventory, reasoning summaries and revision history. No
mathematical correctness claims are imported from that exemplar. A full reference
clone was unnecessary for these organizational decisions. The inherited prior-art
report is preserved as dated historical research; all external assertions remain
qualified. No new mathematical novelty claim was introduced and no benchmark
against a published method was run. Future venue choices remain unrestricted.

## Validation boundary

See `validation.txt` for captured commands and outcomes. The three supplied tests plus the vertical-section regression test
cover all 172 subsets over primes 2,3,5,7, singleton cubic moments through p=101,
and zero-fiber factorization. Catalogue checks cover unique IDs, family counts,
local references, ledger status agreement, theorem/proof sections and dependency
cycles. They do not mechanically prove manuscript semantics.
Repository checks cover local Markdown destinations/fragments, original source
hashes and common credential patterns. Manual inspection of primary sources found
mathematical material and project conversation titles, with no unrelated private
information identified. Pattern checks cannot certify absence of all secrets.
Local checks and LaTeX compilation are separate from GitHub Actions, which has
been configured but has not run remotely. No Lean check is applicable.

## Publication blockers

`gh auth status` reports an invalid token for the configured account.
`gh api repos/zitterbewegung/dabook` returns `error connecting to api.github.com`.
Public HTTPS clone and `git ls-remote` succeed. These establish read access only;
write permission remains unverified. No credentials were printed or copied.
No push or PR creation was attempted: the user's global instruction requires
separate authorization after presenting the completed draft. Authentication must
also be repaired before API verification and PR creation can succeed.

Final remote read-back attempt: `git ls-remote --heads origin` failed with
`Could not resolve host: github.com`. Earlier clone and remote enumeration
succeeded; network/DNS access is currently also a blocker. The local working
tree is clean and main plus all four archive commits are verified ancestors.
The release contains 81 tracked files. No remote release branch or PR is claimed.
