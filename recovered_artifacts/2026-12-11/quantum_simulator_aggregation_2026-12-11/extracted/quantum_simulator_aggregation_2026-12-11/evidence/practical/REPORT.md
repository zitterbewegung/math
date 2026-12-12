# Are the other simulators practical?

For one selected output probability on an Apple M5 Pro, Aer MPS completes the 36-qubit coupled rank-one circuit in 110 ms and uses 98.8 MiB of peak process memory. A random 18-qubit commuting circuit reverses the ranking. Aer state vector takes 22.1 ms, qsim takes 27.6 ms, and Aer MPS takes 9.52 seconds. The best choice changes even within the binary cubic IQP family.

## Measurements

Values are medians of five requests for the probability of the all-zero output. The simulator and circuit objects are rebuilt for each request. Timings include translating the common flat gate list, simulator construction, execution and scalar extraction. Fixtures, exact reference preparation, library imports, process launch and a two-qubit warm-up are outside the timer. For the timed exact family evaluator, recognizing and checking the gate pattern is inside the timer. No sampling is used.

| Circuit | Gates | qsim CPU | Aer state vector | Aer MPS | Exact family evaluator |
|---|---:|---:|---:|---:|---:|
| Coupled triples, 18 qubits | 177 | 51.1 ms | 42.5 ms | 14.7 ms | 0.0229 ms |
| Coupled triples, 24 qubits | 308 | 5.68 s | 4.52 s | 36.4 ms | 0.0402 ms |
| Coupled triples, 36 qubits | 678 | 512 GiB vector estimate | 1 TiB vector estimate | 110.0 ms | 0.0982 ms |
| Random cubic, 18 qubits | 96 | 27.6 ms | 22.1 ms | 9.52 s | Outside family |
| GHZ chain, 128 qubits | 128 | Above vector budget | Above vector budget | 1.29 ms | Outside family |

Stim completed the 128-qubit GHZ query in 10.2 ms using its reference sample and determined measurement count. A sequential postselection implementation took 39.7 ms. Stim's Clifford tableau method applies to GHZ. The remaining cases include CCZ. None of the estimated dense-vector entries are timeouts. The benchmark skipped allocations when the dense state alone would exceed 2 GiB. At 24 qubits, peak RSS was 341 MiB for qsim, 352 MiB for Aer state vector and 97.8 MiB for Aer MPS. These figures include Python, imports and native libraries. They are process high-water marks, not incremental memory estimates.

All 80 timed external-simulator queries agreed with the exact reference probabilities to relative error below 0.000002. Fifteen additional timed calls measured the exact family evaluator itself. The two-state evaluator returns an exact rational. qsim uses numerical state-vector amplitudes and Aer uses double precision. Aer MPS used a truncation threshold of zero and no user-specified maximum bond dimension. Its CCZ adapter uses an H, native CCX and H on the target. Aer state vector takes CCZ directly. All adapters use the gate list without an external optimization pass. Engine-specific compilation is included. One thread was requested for each simulator supporting the setting and its math libraries.

### How much does ordering matter?

The same diagonal gates commute. For the ranked circuits, the first run grouped CZ gates by the two complete triples they connect. A second run sorted all internal gates by the integer mask of their wires. Both arrangements use the same gates, same unitary, output query, backend, and backend settings. Sorting is included in the second run.

| Circuit | Aer MPS, grouped by blocks | Aer MPS, wire-mask order |
|---|---:|---:|
| 18 qubits | 14.7 ms | 42.5 ms |
| 24 qubits | 36.4 ms | 167.1 ms |
| 36 qubits | 110.0 ms | 911.4 ms |

Thus the same 36-qubit unitary produces an 8.29-fold difference on the same machine. The ranking of simulators should be interpreted alongside the gate order and the preprocessing allowed.

## Comparison with the unified simulator

The saved Linux x86-64 benchmark timed the unified engine at 41.55 ms on the 18-qubit coupled circuit and 92.51 ms on the 36-qubit coupled circuit. Its measured Aer MPS times were 155.50 ms and 2,571.21 ms respectively. Its 128-qubit GHZ result was 0.643 ms for unified and 24.87 ms for Aer MPS. These were cold-plan median-of-three results including frontend and transpilation work. The original unified package was unavailable for execution in the current benchmark. The archived numbers describe that run, and the new Mac measurements cover the competing simulators. A hardware-matched speed ratio comparing fresh Aer results to historical unified results is unavailable.

The coupled fixtures were reconstructed from the project report. The 18- and 36-qubit reconstructions agree with the saved qubit and gate counts and the target probabilities. The exact fractions are 5329/16777216 and 2122849/281474976710656. The precise archived gate order was unavailable for comparison. The local 24-qubit member and the random control extend that comparison. The random instance uses seed 20261210, 36 distinct CCZ gates and 24 CZ gates. It has zero-output probability 1/65536, verified by direct signed enumeration. GHZ has probability 1/2. These cases assess one selected probability on one CPU. They do not measure full state production, repeated-shot throughput or GPU performance.

The strongest outside result on this benchmark is simpler than a general simulator. The timed family evaluator verifies the complete interaction pattern directly from the gate list and obtains the 36-qubit answer in roughly one ten-thousandth of a second. This family alone establishes no need for a general exponential contraction. The unified simulator serves a broader gate set and can search for structure across residual problems. The 2026 paper's expected-time exponent 0.552 for one unrestricted cubic gap is an announced algorithm. I found no public executable for that theorem in the sources checked, so its wall time and practical crossover remain unmeasured.

## Exact reference for the coupled fixtures

A block contains three bits with one internal cubic sign. Distinct blocks have all nine pairwise CZ interactions. With block parities p and q this cross phase contributes the sign (-1)^(p q). Inside one triple the sum of the cubic signs is 4 on even parity, and 2 on odd parity. If E and O are the summed weights with even and odd cumulative parity, appending a block updates them to (4E - 2O, 2E + 4O). Starting from (1, 0), the exact probability on n qubits is (E+O)^2 / 2^(2n). The implementation validates the explicit CCZ partition, cross-block CZ set and Hadamard layers before applying this formula. Direct enumeration cross-checks it at 18 qubits. This specialization handles the exposed complete-coupling pattern. Hidden bases and more general low-rank cuts need additional algorithms.

## Reproduce

The run used macOS on an Apple M5 Pro with 48 GB RAM, Python 3.12.16, qsimcirq 0.22.1, Cirq 1.7.0, Aer 0.18.4, Qiskit 2.6.3, Stim 1.16.0 and NumPy 2.5.5. The machine also had other normal system activity. Each method/fixture pair ran in a separate worker with a 75-second external deadline. Repetitions shared imports but had fresh simulator objects.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python benchmark.py --methods qsim aer_sv aer_mps stim rank_formula --out rerun/main
python benchmark.py --methods stim_flow --cases ghz128 --out rerun/stim
python benchmark.py --methods aer_mps_mask --cases rank18 rank24 rank36 --out rerun/order
```

The results, stim_check and order_check directories contain the per-trial probabilities, elapsed seconds, peak resident memory in MiB, case summaries, exact references, skip reasons and environment details for the three commands. The file archived_subset.csv contains the relevant rows from the saved unified_quantum_benchmarks.csv.

## Sources

- [Google qsim hardware and memory guidance](https://quantumai.google/qsim/choose_hw)
- [Qiskit AerSimulator methods and numerical options](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html)
- [Gidney, Stim, Quantum 5, 497 (2021)](https://quantum-journal.org/papers/q-2021-07-06-497/)
- [Bläser et al., Theorem 37 and work-in-progress reference](https://arxiv.org/html/2609.39918v1)
- [Saved unified simulator report](https://chatgpt.com/library?file_id=libfile_fde3_f-0072b7eaab548191a133f9bc8c2101fa_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal)
