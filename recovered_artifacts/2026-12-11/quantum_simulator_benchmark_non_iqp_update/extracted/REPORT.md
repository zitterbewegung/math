# Quantum simulator benchmark update — non-IQP routes

The prior matrix-module benchmark remains included as its original archive. This update reruns the separate structured simulators for Grover, Simon, QFT, phase estimation, ideal Shor order finding, QAOA, and Hamiltonian dynamics. It also compares the project's exact dynamic stabilizer-nullity simulator against Aer MPS and qsim on an interleaved Clifford+CCZ circuit. The archived generic Clifford+T, Bernstein–Vazirani and GHZ results are retained.

## What each simulator uses

| Route | Required input or verified structure | Output and cost driver |
|---|---|---|
| Grover rotation | Public singleton equality oracle, known iteration count and requested output | One bin via a two-dimensional rotation. The black-box unknown-mark search does not receive the marked item. |
| Simon linear algebra | Public affine map in binary rows | Terminal input-register distribution is uniform on the row space. Polynomial exact evaluation or draws by elimination. |
| Product-state QFT | Product-state factors and terminal Fourier readout | One bin from a product of n scalar factors. A measured shortcut cannot replace a coherent QFT inside a larger circuit. |
| Phase estimation | Explicit diagonal generator and basis eigenstate | Derive the phase, then evaluate the counting-register Dirichlet kernel. A generic unitary does not supply its eigenphase. |
| Ideal Shor order finding | Public N and unit a with compact arithmetic access, no supplied order | Baby-step/giant-step discovers the order in O*(sqrt(N)) time and space. Exact fair-bit draws after preparation are for the counting register. The logical-wire exponent counts m=2b control wires plus b target wires, where b=ceil(log2 N). |
| Local QAOA | Weighted graph, explicit angles, plus-state input and a local target | One edge expectation. Reverse causal-cone pruning costs poly(input) times 2^h for cone size h. This is a selected observable, and complete-graph cones may already be full at depth one. |
| Number-conserving Hamiltonian | Verified hopping and diagonal interactions preserving excitation count, basis input of weight k | Selected complex transition amplitude in the binomial sector C(n,k). For k=floor(n/4), the dimension is at most about 1.755^n. The controlled Taylor truncation is separate from floating-point roundoff. |
| Dynamic Clifford+CCZ | Raw supported gate list and zero basis input | Exact marginals and samples. Work tracks peak stabilizer nullity, the number of temporarily active nonstabilizer qubits. Cancellations can return released directions to the tableau. |
| Static conserved Pauli sectors | Raw listed Clifford+CCZ gates and a verified common commuting sector certificate | Selected exact amplitudes, Pauli expectations, probabilities and exact samples. The sector count controls the exact cost, and the route can decline. |
| Generic exact weighted phase | Discrete supported gates, including S and T, with basis input | One exact probability or other supported query after phase lowering and simplification. Performance depends on the number and structure of residual variables. |

## Interpretation and integration

- The fresh family timings compare an explicit high-level descriptor against the included dense Python references. The specialized route does its applicable discovery starting from that descriptor. No arbitrary gate-list recognition or cross-hardware speed ratio enters those tables.
- The fresh dynamic test starts from the same full gate list. Eleven CCZ rounds alternate with Hadamards on three active wires. The remaining wires prepare an independent GHZ state. The static verifier rejects the circuit, while the dynamic implementation peaks at nullity three. Both tested representations can exploit this deliberately low-complexity example. The test measures one joint event and complete output strings. An independent exact reference checks the specified probability and the support of every draw. qsim uses complex64 and Aer uses numerical MPS. The integer dynamic sampler returns exact draws under fair bits. Warm timing includes native snapshot reinitialization or CDF creation. Peak memory was not isolated per backend in this run.
- Full circuit simulation, selected output evaluation, exact terminal samples, and approximate selected expectations have distinct costs. Observable slicing, Pauli propagation, and conserved-sector checks can be used when their respective output contracts and verified conditions apply. They do not provide a new bound for private-space discovery or verification in the matrix-module benchmark.
- The separate quandle Fourier-sector results supply another transferable idea for eligible non-IQP circuits. Fixing conserved Fourier labels selects a conditional Clifford circuit. The archived guarantee gives exact base-only samples on the stated affine/cocycle model. Computing a selected probability can be harder than sampling in that broader model. Clifford and small-nullity paths are relevant when the whole requested boundary is certified.
- The existing unified engine's archived one-probability comparisons demonstrate broad coverage and mixed rankings. It beat the measured Aer MPS reference on 128-qubit GHZ (0.643 ms versus 24.871 ms) and explicit 64-qubit Bernstein–Vazirani (4.913 versus 7.801 ms). Aer MPS won on explicit 128-qubit Bernstein–Vazirani (10.523 versus 18.123 ms). NumPy statevector won on the 8- and 12-qubit mixed Clifford+T examples (0.444 versus 2.941 ms and 2.389 versus 6.583 ms). Explicit Bernstein–Vazirani exposes the oracle's string in the description. These are the original three-run measurements from that separate harness.

The rerun quandle compiler compressed a constructed rank-one translation schedule from 2,048 fiber Hadamards to two and from 3,072 gates to 2,049. This is a gate-count result under the architecture's permitted affine operations. Its execution log separately checks 60 exact Fourier-history probabilities and 640 exact clean-fiber CCZ compilation comparisons. The weighted-signature rerun checked 200 Clifford+T+CCZ comparisons against statevectors and 80 higher-dyadic or controlled-phase circuits. Those logs supply correctness evidence rather than an all-circuit wall-time comparison.

A separate archived depth-one QAOA benchmark on the Florentine graph found a 0.0431 ms specialized edge formula, 5.9942 ms for Aer MPS, and 293.0486 ms for the general dense fallback. The fixed-angle 34-qubit Karate graph edge formula took 0.0873 ms. These are mean objectives with their own graph and angle parameters, distinct from the new single-edge tests.

The 16 rerun family comparisons agree with their dense references to within 2.6e-15 absolute error. The exact ideal-order sampler independently discovers r=6 for N=21 and a=2 and draws the entire 10-bit measured counting register. Its single run and histogram are reported separately. A boundary script covers 501 nonlinear Simon period fixtures, a dense QAOA cone, a coherent QFT/inverse-QFT counterexample to premature measurement, and leakage under a transverse drive.

The retained weighted-signature engine gives an additional parameterized route for explicit nonadaptive Clifford+T+CCZ gate lists with affine acceptance events. It lowers the doubled probability calculation to a weighted mod-eight phase, solves affine constraints, and reduces the residual before searching for a signature certificate. Its stated bound is $2^{O(r)}$ times a polynomial in the explicit circuit length, with $r$ the optimal signature codimension of the reduced phase. This is a bound for the selected probability, with separate work for stronger output contracts. Exact optimization of the signature dimension has a different bound. This engine and the quandle-sector compiler are available as complete source archives in the update.

## Prior art and scope

The Grover rotation is derived by Boyer et al. The black-box limitation is part of the access model. Browne's semiclassical terminal QFT, Cleve et al.'s phase-estimation analysis, and Shor's order-finding Fourier formulas cover the core Fourier mechanisms. The local-observable cone is explicit in Farhi, Goldstone and Gutmann §II. Weinberg and Bukov demonstrate magnetization-sector reduction for XXZ dynamics in QuSpin. These comparisons establish how the routes combine in the project portfolio and where their implementations help. The known individual mechanisms are not claimed as new algorithms.

- [Boyer et al., Tight bounds on quantum searching](https://arxiv.org/pdf/quant-ph/9605034)
- [Ye et al., Theorem 1 for generalized Simon](https://arxiv.org/pdf/1907.07367)
- [Browne, Semiclassical QFT](https://arxiv.org/pdf/quant-ph/0612021)
- [Cleve et al., phase estimation and order finding](https://arxiv.org/pdf/quant-ph/9708016)
- [Farhi, Goldstone and Gutmann, QAOA §II](https://arxiv.org/pdf/1411.4028)
- [Weinberg and Bukov, QuSpin](https://arxiv.org/pdf/1610.03042)
- [Project compiler and simulator index](https://chatgpt.com/library?file_id=libfile_fde3_f-cbc38abf3b308191ae445e7fe0b8fd98_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal)
- [Original unified simulator report](https://chatgpt.com/library?file_id=libfile_fde3_f-0072b7eaab548191a133f9bc8c2101fa_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal)

## Reproduction

The fresh runs used Linux x86-64 on an Intel Xeon Platinum 8573C, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, qsimcirq 0.22.1, Qiskit 2.6.3 and Aer 0.18.4. The dynamic run uses one logical CPU. Use any available CPU for the affinity setting. All timings are elapsed wall-clock time on CPU.

```sh
python3.12 -m venv .env
. .env/bin/activate
python -m pip install -r requirements.txt
unzip -q retained/quantum_gadget_research.zip -d engine
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python families/family_bench.py --out families/results.json
python families/order_sampling.py --out families/order_sampling.json
python families/boundary_checks.py > families/boundary_checks.json
python engine/quantum_gadget_research/dynamic_nullity.py
unzip -q retained/quandle_sector_compression.zip -d engine
python engine/quandle_sector_compression/checks.py
unzip -q retained/signature_priorities_research.zip -d engine
python engine/signature_priorities/checks.py
taskset -c 1 python engine/benchmark_nullity.py
python render.py
```
