# PennyLane port microbenchmark

PennyLane 0.45.1; 7 shuffled measured repeats after one warm-up per case/method.

Every backend receives the same preparation and returns the same small analytic marginal. The dense default.qubit algorithm can construct a full vector internally. All results are checked against default.qubit before and during timing.

Fresh timing starts before constructing the native simulator or PennyLane device/QNode. It ends after extracting the returned numerical probabilities. Imports, fixture generation, installation and warm-up are excluded. Reused-QNode timings exclude device/QNode creation but include tape construction, preprocessing and a fresh execution (cache=False). Native setup includes compilation; QNode compilation falls within execution, so the CSV setup/execution columns are diagnostics rather than identical sub-boundaries.

| Fixture | Native fresh (ms) | Unified QNode fresh (ms) | Default QNode fresh (ms) | Unified QNode reused (ms) | Default QNode reused (ms) |
|---|---:|---:|---:|---:|---:|
| phase_1 | 0.257 | 0.550 | 0.844 | 0.550 | 0.554 |
| mixed_8 | 19.446 | 28.890 | 4.753 | 23.307 | 4.904 |
| coherent_6 | 4.952 | 5.732 | 3.393 | 5.800 | 2.943 |
| ghz_12 | 0.316 | 0.788 | 1.423 | 0.760 | 1.445 |

Maximum absolute error over all measured records: 1.05e-15.

These four small workloads measure integration overhead and preserve regressions. They do not establish a general speed ranking. The coherent fixture is explicitly synthetic. Exact arithmetic is internal to the unified engine; standard PennyLane results are floating-point arrays, while compile_exact provides native exact-value access.

Reproduce from the installed project directory:

```bash
python benchmarks/port_benchmark.py --repeats 7 --output port_results
```

Raw inputs, all individual timings, source SHA-256 hashes, versions and the thread environment are in the adjacent benchmark JSON/CSV files.
