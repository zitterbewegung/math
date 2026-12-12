# December 11 quantum simulation evidence update

Start with quantum_simulator_aggregation_2026-12-11.md.

- quantum_simulator_benchmarks_2026-12-11.csv contains 409 source-linked records.
- claims_ledger.csv contains 28 claims and their scope boundaries.
- evidence/ includes source reports, benchmark records, verification scripts and logs, and the December 10 baseline data. The original benchmark source code remains in its source archive under the identity recorded in sources.json.
- case_metadata.json records phase fingerprints for both scrambled benchmark families.
- structural_replay.log records the freshly rerun proof-note reference checks.
- aggregation_validation.json gives the regenerated counts and audit checks.

Rebuild the CSVs and check the copied source hashes with Python 3:

```bash
python aggregate.py
```

Replay the structural reference code without running the historical performance campaigns:

```bash
cd evidence/structural
python verify.py
python verify_queries.py
```

The original stopwatch measurements are retained observations. A record may be a completed run, summary, or resource-related noncompletion. Use the series, output contract and timing boundary fields before comparing timings.
