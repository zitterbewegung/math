# Quandle Lean inventory — historical sources only

No new theorem has been independently replayed in Lean. The existing `formalization.yaml` verified list remains unchanged. Original files are listed in the [source inventory](../sources/quandle-2026-11-27--2026-12-04/README.md).

| Source | Reported scope / replay status |
|---|---|
| `Displacement.lean`, `Orbit.lean`, `geometric_free_quandles_displacement.zip` | Supporting Bass–Serre orbit/displacement arguments. The source notes Lean unavailable. No replay. |
| `quandle-lean-formalization.zip`, `quandle-paper-and-lean-revision.zip` | Historical audits and formal modules; map exact declarations to manuscript claims, check axioms and kernel replay. |
| `quandle-braid-build-kit.zip`, `quandle-braid-lean-paper.zip`, `boolean_braid_formalization.zip` | Initialized braid/gate/bridge modules; not full braid complexity proofs. |
| `qmin_complexity_research_2026-11-27.zip`, `quandle_lambda_research_2026-11-27.zip` | Historical reports of 59 and 71 Lean declarations, respectively. Neither count was replayed in this ingestion. |
| `tree_qeq.zip`, `tree-qeq-parity-investigation.zip`, `centralizer-cancellation-study.zip`, `treeqeq_research.zip` | Supporting lemmas and proof attempts; avoid conflating imported lemmas with full classification. |

Required next step: pin toolchain and Mathlib, verify source hashes, clean build, inspect `sorry`, `admit`, axioms and theorem statements, record logs, and update the checker before assigning `FORMALLY_VERIFIED`.
