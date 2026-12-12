# A unified exact simulator for quantum computations

## Outcome

This continuation produced a working Python simulator with **one circuit representation, one recursive contraction engine, one cache, and one exact output API**. The earlier algebraic techniques now simplify parts of the same computation. The implementation also extends the preceding real-phase compiler to exact S and T phases and their inverses.

The main achievement is executable integration with a precise semantic contract. It is not a universal polynomial or subexponential simulation theorem. The performance evidence is mixed: combining structural reductions improves the tested 36-qubit low-rank family by **2.32 times**, but recognition overhead makes several small and public-graph cases slower than a simpler independent reference. Both findings are retained below.

The complete implementation, examples, tests, proof argument, primary-source comparison, provenance hashes, and raw measurements are included in the source archive. The runtime has no third-party dependency. NumPy and Qiskit/Aer are optional validation and benchmark dependencies.

## 1. What changed

The latest historical code already had coherent real path-sum lowering. It could replace verified algebraic windows while preserving incoming entanglement and later reuse. The separate `EnhancedAutoIQP` interface still chose among whole-circuit simulators. This continuation uses the coherent algebraic identities as local transformations and builds a common residual evaluator around them.

| Contribution | Status in this continuation |
|---|---|
| Weighted Boolean phase representation modulo eight | Implemented for the full supported gate list, including exact complex phases |
| Affine wire propagation and output constraints | Integrated directly; X/CNOT/SWAP need no extra path variables |
| Clifford and Gaussian elimination | Integrated as exact rules that return to the same residual loop |
| Cubic-radical pinning | Reuses retained exact algebraic primitives and emits a smaller shared residual |
| Low-rank quadratic cross cuts | Emits sums of products of smaller shared residuals; chosen cut rank is computed exactly |
| Hidden relative-polar algebra discovery | Inherited recognizer with full candidate checks, explicit size/call caps, and rejected-attempt timing |
| Coherent algebraic windows | Verified kernels compiled into the weighted phase representation |
| Accepted algebraic scalar reduction | Returns a certified quadratic residual to the common engine; no historical gap evaluator is called |
| Exact public outputs | Amplitudes, full-string probabilities, marginals, products of output Z observables, and full-output samples |
| Resource accounting | Cumulative nodes, cache sizes, contraction time, represented terms, discovery calls, and explicit refusal |

The historical source files used by the new package are preserved byte for byte under `vendor/originals`, with hashes in its provenance manifest. The preceding research archives remain separate and unchanged.

## 2. One shared mathematical object

For a basis input, the compiler maintains

\[
|\psi\rangle=2^{-h/2}\sum_{x\in\mathbb F_2^m}
\omega^{P(x)}|a(x)\rangle,
\qquad \omega=e^{i\pi/4},
\]

where `P` is a sparse multilinear Boolean polynomial modulo eight and `a` is an affine output map. The Boolean relation `x_i^2=x_i` is used during substitution. This retains lower-degree terms created by changes of coordinates.

Every amplitude numerator is a four-integer element of `Z[omega]`. Its square-root-of-two denominator exponent is explicit. A probability is represented exactly as `a+b*sqrt(2)` with rational coefficients. For example, `H T H` on zero has zero-output probability `1/2+sqrt(2)/4`; this value is preserved exactly, rather than being forced into a rational-only probability representation.

The common evaluator repeatedly removes constants and unused variables, splits independent components, eliminates affine or Clifford structure, applies certified structural rewrites, or conditions a remaining variable. Every child returns through the same evaluator and residual cache. A factor discovered after a branch can therefore benefit from the same algebraic reductions as the original problem.

The algebraic certificate rule now exposes its remaining quadratic expression to that same evaluator. This is consequential for both architecture and accounting: its child work consumes the common node budget, and its repeated residuals can use the common cache. A regression explicitly forbids calls to both retained `compiler.gap` and `algebra.gap` while an accepted hidden-algebra contraction succeeds.

### Queries and coherent behavior

A complete amplitude imposes affine output equalities and then contracts the remaining phase. An event probability contracts the doubled bra–ket expression, with equality on every unobserved output as well as the requested event. It therefore sums interference before returning a probability.

A verified IQP window is replaced by its full input-to-output kernel. Its internal Fourier labels are not measured or randomly chosen during compilation. This is why the same replacement remains valid when the window's input is entangled with a spectator or when its wires are reused later.

Sampling uses exact conditional public probabilities. A stream of random bits refines a dyadic interval until its position relative to an algebraic threshold is decided by exact comparison in `Q(sqrt(2))`. Under the usual independent-unbiased-bit model, this is exact sampling and terminates almost surely. It is not sampling signed or complex path weights.

The detailed inductive argument and local identities are in `docs/CORRECTNESS.md`.

## 3. Execution evidence of composition

### Entangled, reused algebra window with complex phases

The frozen 11-qubit constructed fixture contains 108 gates. Its algebraic window receives an entangled input and is followed by output reuse, complex phases, and a nonlinear reversible gate. The simulator receives only the flat gate list.

For outcome 2 it returns exactly

\[
P(2)=\frac1{1024}-\frac{\sqrt2}{2048}.
\]

The trace records one verified algebraic window, eight path variables saved, four weighted-phase gates, one nonlinear reversible gate, endpoint-constraint rank eleven, and three affine eliminations plus one branch in the common contractor. Independent gate-level references agree with the result.

This is an integration test, not a small-case speed advantage: at this size, discovering the window costs more than the saved execution work.

### Repeated low-rank cuts inside one query

The 36-qubit constructed fixture consists of twelve cubic blocks connected by dense quadratic couplings of rank one across the selected component cuts. No partition or rank certificate is supplied to the simulator.

The exact result is

\[
P(0)=\frac{2,122,849}{281,474,976,710,656}.
\]

Its trace contains eleven rank-one cut reductions, twenty-two sectors, forty-two residual-cache hits, and eighteen branches. The cuts produce smaller problems that are then simplified and cached by the same engine. These counters substantiate actual composition rather than an API that simply chooses a preexisting simulator.

## 4. Benchmarks

### Method

The final comparison uses eleven frozen workloads and three measured repetitions per implementation and workload. Each run constructs a fresh simulator from the same gate list and requests the same single-output probability. Bernstein–Vazirani queries its target string, rather than a trivially wrong string; the coherent-window query is the nonzero outcome 2. Other cases query zero.

The measured interval includes frontend construction, structure discovery and verification, compilation or transpilation, execution, and scalar extraction. Imports, fixture generation, worker startup, and a small initialization warmup are excluded. No compiled plan is reused between measured runs. Aer and BLAS are configured for one thread.

The environment was Linux x86-64, Python 3.12.16, NumPy 2.5.5, Qiskit 2.6.3, and Qiskit Aer 0.18.4. The core result uses exact arithmetic. The dense and Aer references use floating-point amplitudes; the separate Boolean factor-table reference uses exact signed-int64 counts within its declared dimension guard. Aer MPS has no intentional truncation configured, but remains a numerical calculation.

Final-source unified measurements and the independent references were taken in separate, individually shuffled batches on the same environment. Their individual records and source hashes are retained. Three repetitions provide a useful initial comparison, not confidence intervals or a cross-machine performance study.

### Final median end-to-end times

All entries are milliseconds. The comparison column chooses the fastest independent implementation that completed this particular workload among the implementations actually tested.

| Workload | Qubits | Unified | Fastest completed independent reference | Reference time |
|---|---:|---:|---|---:|
| Bernstein–Vazirani | 64 | 4.913 | Aer MPS | 7.801 |
| Bernstein–Vazirani | 128 | 18.123 | Aer MPS | 10.523 |
| GHZ state preparation | 128 | 0.643 | Aer MPS | 24.871 |
| Mixed Clifford+T | 8 | 2.941 | NumPy statevector | 0.444 |
| Mixed Clifford+T | 12 | 6.583 | NumPy statevector | 2.389 |
| Florentine graph with triangle phases | 15 | 28.650 | Exact integer factor elimination | 0.969 |
| Karate graph with triangle phases | 34 | 40.101 | Exact integer factor elimination | 4.818 |
| Scrambled GF(4) algebra family | 10 | 32.579 | NumPy statevector | 0.857 |
| Entangled and reused algebra window | 11 | 39.261 | NumPy statevector | 1.342 |
| Coupled rank-one-cut family | 18 | 41.548 | Exact integer factor elimination | 24.242 |
| Coupled rank-one-cut family | 36 | 92.512 | Aer MPS | 2,571.213 |

The mixed circuits are seeded synthetic inputs. The algebraic and rank-one-cut examples are deliberately constructed structural families. The Florentine and Karate graphs are frozen observed graphs, but their conversion to phase circuits is a chosen circuit construction. None of these facts should be described as an unqualified practical-application benchmark.

The 36-qubit structural example is **27.8 times faster** than the fastest completed independent reference in this batch. The exact table contractor refuses its 36-variable bucket before allocation under its 22-variable guard. That refusal is an implementation resource limit, not a lower bound or proof that other tensor methods cannot exploit the same low-rank structure.

Aer MPS hit the twelve-second worker deadline on the Karate case in all three trials. A separate exact tensor reference solves it in 4.818 ms, faster than unified. Therefore the timeout is not evidence of a performance win on that case. The external deadline includes startup and warmup and is not a clean execution-time lower bound.

### Ablation evidence

| Workload | All enabled | Relevant rules disabled | Consequence |
|---|---:|---:|---|
| Coupled rank-one36 | 92.512 ms | 215.067 ms without radical/cut rules | Structural composition improves this case by 2.32 times |
| Scrambled algebra10 | 32.579 ms | 20.591 ms without algebra recognition | Discovery costs more than it saves at this size |
| Coherent window11 | 39.261 ms | 12.610 ms without algebra recognition | Coherent reduction is correct but slower here |

The ablation isolates the measured effect of those rules inside the common engine. It does not establish an asymptotic speedup or prove that the heuristic ordering is optimal.

### Preparation and execution

| Workload | Constructor median | Query median |
|---|---:|---:|
| Florentine15 | 27.182 ms | 1.434 ms |
| Scrambled algebra10 | 31.694 ms | 0.865 ms |
| Coherent window11 | 37.828 ms | 1.429 ms |
| Coupled rank-one18 | 33.704 ms | 8.131 ms |
| Coupled rank-one36 | 4.100 ms | 88.666 ms |
| Karate34 | 1.294 ms | 38.803 ms |

These are separate median-of-three quantities, so their sum need not equal the median total. They identify distinct optimization needs: discovery dominates the small recognized windows, while residual contraction dominates the larger graph and coupled cases. Repeated-query amortization is plausible from the interface, but no broad amortized-performance claim is inferred from these cold-query measurements.

The merged dataset contains 138 runs: 132 successful outputs, three Aer MPS timeouts, and three exact-table allocation refusals. Every workload has a completed independent comparison. The maximum observed absolute probability discrepancy was approximately `1.006e-12`. Raw data, full method tables, guards, and per-run statistics are in `benchmarks/results/`.

## 5. Correctness and implementation checks

The final suite passes **36 test groups** in the recorded run. It includes independent exact cyclotomic statevector checks and independent floating-point matrix action. Selected finite coverage includes 800 arbitrary weighted phase sums, 320 Clifford phase sums, 448 elimination-star cases, 300 affine substitution cases, 320 cubic instances tested under four radical/cut configurations, and eighty cross-cut matrices.

At the circuit level, sixty mixed-gate circuits through six qubits were checked across their complete output distributions, with 1,260 amplitude comparisons and corresponding probability checks. Additional tests cover a seven-qubit parity/T/high-degree phase, a 128-qubit GHZ circuit, nonzero basis inputs, global complex phase, overlapping windows, exact event probabilities, all conditional sampling prefixes of a small circuit, resource refusal, and invalid-input handling.

These categories are not independent theorem proofs and should not be added into a misleading total. Statistical shot checks are separate from exact conditional-law checks. The implementation has not been certified by Lean or another formal kernel.

A standalone wheel was also installed outside the source tree and exercised without site packages, checking that the package needs no NumPy runtime, external archive extraction, or top-level legacy module aliases. Source-integrity checks confirm all twelve retained originals against their provenance hashes.

## 6. Resource bounds and what is proved

Semantic correctness follows by induction over exact gate identities and exact residual rewrites, together with the stated validity of accepted retained algebraic certificates. Component multiplication, affine substitution, Gaussian elimination, radical summation, rank-cut conditioning, and exhaustive branching preserve the same scalar sum. Strictly smaller children ensure recursive progress when a resource budget permits completion.

A useful accounting equation is

\[
T=T_{\rm compile}+T_{\rm discover}+T_{\rm verify}
  +T_{\rm query\ reduction}+\sum_{v\in\mathcal R}T_v,
\]

where `R` is the set of residuals actually evaluated, including repeated evaluations after cache eviction. The counters and timings expose these costs rather than treating a supplied certificate as if it had been freely discovered.

On a chosen cross cut of rank `r`, the rule creates `2^r` pairs of smaller residuals. On a cubic radical isotropic subspace of dimension `k`, it replaces those directions by an exact factor `2^k` and affine derivative constraints. Those statements describe the implemented identities; a large supply of cuts or a small final residual does not by itself bound discovery, intermediate expression growth, or the whole recursion tree.

The worst case remains exponential. The chosen cut is a bounded heuristic, and recognition is sufficient but incomplete. There is no proved guarantee that every enabled optimization improves runtime or that the unified engine is as fast as the best independent simulator on every input.

The contraction timeout is cooperative. It cannot interrupt an ongoing Python algebra routine. Frontend recognition has separate size and call caps. Cache limits count terms and entries, not resident bytes. A returned `BudgetExceeded` is an explicit failure to complete within a configured resource policy, with no hidden approximation.

## 7. Novelty assessment

Novelty, correctness, and usefulness are separate. A working integrated program is a concrete new implementation in this project. The general architecture of shared symbolic sums and interleaved simplification has strong prior art.

| Claim | Assessment from inspected primary sources |
|---|---|
| Shared symbolic sum followed by residual evaluation | Established in Amy–Stinchcombe, Algorithms 1–2 |
| Simplify again after recursive decomposition | Explicit in Kissinger–van de Wetering's ZX simulation algorithm |
| Cubic controls followed by quadratic evaluation | Established by Montanaro, Proposition 13, with discovery discussion |
| Structural graph decomposition combined with tractable algebraic pieces | Established in the inspected 2026 rank-width/ZX algorithms |
| The inherited relative-polar certificate discovery with its precise characteristic-two guarantees | This continuation does not replace its standalone prior-art audit; no equivalent theorem was established by the architectural sources checked here |
| This particular verified composition, complex-phase extension, and implementation | No equivalent complete algorithm identified in the sources checked; absence from the search is not proof of novelty |
| General performance superiority or unrestricted subexponential simulation | Not established |

The strongest defensible distinction remains the exact discovered certificate, its verification and coherent use, and the measured behavior of the combined engine. A claim that another framework recovers that result needs a matching construction, assumptions, and discovery cost. A general tensor representation alone does not establish equivalence.

Primary comparisons: [Amy–Stinchcombe](https://arxiv.org/pdf/2408.02778v2), [Kissinger–van de Wetering](https://arxiv.org/pdf/2109.01076), [Montanaro](https://arxiv.org/pdf/1607.08473), [Kuyanov–Kissinger](https://arxiv.org/html/2603.06764v1), and [Codsi–Laakkonen](https://arxiv.org/html/2603.06377v1). `docs/PRIOR_ART.md` records exact sections, guarantees, distinctions, and additional inspected sources.

## 8. Present scope and the next substantive improvement

This release supports ideal unitary circuits over the listed discrete gates and computational-basis inputs. It does not provide arbitrary-angle rotations, noise, reset, adaptive measurement, GPU execution, differentiation, or a PennyLane drop-in device. Preparing an initial state with supported gates is allowed; arbitrary incoming entanglement at an internal recognized window is preserved.

Several historical accelerators remain unported, including the residual-signature automaton, general width planner, dynamic stabilizer-nullity representation, conserved-sector estimators, and certified approximations. The exact status is explicit in `docs/INTEGRATION_STATUS.md`. Their omission does not change the contract of the working implementation, but it prevents describing this release as an integration of every earlier prototype.

The benchmark evidence points to two priorities within this same architecture. First, budget and schedule local certificate discovery more selectively, using cheap necessary tests and estimated savings. Second, integrate ordinary factor-table elimination as an additional residual contraction rule: the independent reference shows that it is valuable on the public graph workloads. Neither improvement requires returning to a collection of whole-circuit simulators.

These are identified next research and engineering targets. The deliverable in this continuation is the functioning unified core, with correctness evidence, explicit limitations, and an honest benchmark baseline against which those changes can be measured.

## 9. Reproduce and use

From the extracted directory:

```bash
python3 -m examples.quickstart
python3 -m pip install numpy
python3 -m unittest discover -s tests -v
python3 -m pip install -r benchmarks/requirements.txt
python3 benchmarks/benchmark_unified.py --repeats 3 --timeout 12
```

The README contains a complete API example, all configuration fields, supported gates, and CLI usage. `results/verification.log` is the final executed test log. `benchmarks/results/validation.json` records independent-reference agreement and limits. `MANIFEST.sha256` covers the delivered source and evidence files.
