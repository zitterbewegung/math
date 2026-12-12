# Quantum simulator aggregation — December 10, 2026

Start with quantum_simulator_aggregation_2026-12-10.pdf or the same-named Markdown report.

## Contents

- Report: current theorem/cost ledger, benchmark findings, corrections, prior-art comparison, and remaining targets.
- quantum_simulator_benchmarks_2026-12-10.csv: 127 normalized retained records across 11 experiment series. Milliseconds unless a field explicitly says otherwise.
- benchmark_records.json: complete heterogeneous records and source metadata. Preserve this if importing the compact CSV into another system.
- claims_ledger.csv: 18 contributions/targets with discovery, evaluation, output, evidence and scope separately identified.
- source_index.md and sources.json: current source identities, versions, stable links and archive members; do not match sources by filename alone.
- SHA256SUMS.txt: checksums for the deliverables, excluding this checksum file and the enclosing ZIP.

## Interpreting data

The compact CSV intentionally has empty fields when a metric was not measured or not applicable. all_record_fields_json retains every original normalized field. A source row can carry several method timings; it is not necessarily one isolated execution. Source statistics and timing boundaries differ between series. Refusals, configured caps and timeouts are not completed runtimes or mathematical lower bounds. Numerical baseline results do not become symbolically exact because the target output contract is exact.

This is an aggregation of retained research evidence, not a new benchmark run or a merged production simulator. The newest code archive and earlier campaign packages are linked in the report. Mathematical proofs in project reports have not received Lean certification or external peer review as part of this audit. The bounded primary-source search supports contribution-specific comparisons, not a proof of novelty.
