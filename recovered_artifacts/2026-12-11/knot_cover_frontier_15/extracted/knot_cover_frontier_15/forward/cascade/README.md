# Local-first versus direct verified geometry

This exploratory paired run asks whether spending up to 100 ms on the local solver improves total wall time on the 55 cases in `data/combined.json`. It uses one geometry deadline of 1 s per pair. Both routes fork their workers from the same Sage Python process after importing both engines. One round contains 55 observations per route.

The local-first route calls `engine/knot_solver.solve(pair, limit=1000)`. A local certificate ends discovery. A timeout or an inconclusive result starts a fresh worker for `hyper/compare.solve`. The direct geometry route immediately starts that geometry worker. The router receives only the signed braids and a case ID for certificate binding. The benchmark attaches reference labels after each run.

A monotonic wall clock covers worker creation, IPC, failed local attempts, termination and cleanup. Each stage must deliver its result to the parent by its deadline. Killing and reaping a worker can extend measured elapsed time beyond that deadline. Replay uses the selected certificate in a fresh child, with 1 s for either route. Geometry replay independently reconstructs both marked canonical triangulations and enumerates their cusp maps. No child inherits prior case results or live triangulations. Module imports and writing logs are outside the per-case wall times. Within each shuffled pair the order alternates between the two strategies. The fixed budget was an exploratory choice on this panel.

## Measured results

Both strategies returned and replayed all 22 reference equivalent verdicts and all 33 reference inequivalent verdicts. Local-first finished 22 cases locally. All remaining 33 hit the 100 ms limit and completed in the geometry worker.

| Time across 55 cases | Local-first total | Direct geometry total | Local-first median | Direct geometry median |
| --- | ---: | ---: | ---: | ---: |
| Discovery | 11.321 s | 11.496 s | 0.283 s | 0.202 s |
| Fresh replay | 7.023 s | 11.795 s | 0.169 s | 0.207 s |
| Discovery and fresh replay | 18.347 s | 23.294 s | 0.451 s | 0.413 s |

Local-first discovery finished sooner on 23 of the 55 paired inputs. The median paired difference was 87 ms slower for local-first. The larger aggregate saving came from replay, which took 4.77 s less over the panel. A single exploratory sweep gives limited precision for the 0.17 s aggregate discovery difference.

## Reproduction

Use a SageMath-compatible Python environment with SnapPy, Spherogram, NumPy and SymPy. Put the environment's bin directory on `PATH` for Sage's GAP subprocess. The recorded versions and input SHA-256 are in `summary.json`. From the unpacked project root run

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python cascade/paired.py --out /tmp/knot-cascade
```

If the Sage environment needs the already installed pure-Python SymPy package, pass `--extra-python-path /path/to/compatible/site-packages`. The benchmark appends that directory after loading SnapPy.

`runs.jsonl` contains the discovery attempts, selected certificate, fresh replay evidence, wall times and expected verdict for every observation. `summary.json` contains sums, medians, success counts and paired differences. Deadline outcomes and wall times depend on machine load and software versions.
