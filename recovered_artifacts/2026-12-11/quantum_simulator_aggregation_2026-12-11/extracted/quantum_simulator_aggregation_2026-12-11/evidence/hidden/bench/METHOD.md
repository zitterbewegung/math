# Benchmark design and reproduction

## Inputs

Every method receives the same public qubit count and the same sorted Boolean algebraic normal form (ANF). A phase f represents H^n diag((-1)^f) H^n on the all-zero input, with Z, CZ and CCZ for the monomials of degree one, two and three. Bit i of an integer labels wire i. All adapters use the same polynomial. qsim and Qiskit may schedule commuting operations through their ordinary frontends. The tensor backend sees a hypergraph of the phase factors directly.

The hidden inputs are the original coupled GF(4) pencil family at seed 77 and r=n/5 controls. The original generator applies a random product of 5n invertible column additions. This gives an invertible scramble of all coordinates. It is not meant as a uniform draw from GL(n,2). No method receives the change of basis, dimension of the private space, or a structural certificate. Hidden inputs at 20, 30, 40, 50, 75 and 100 qubits have respectively 642, 1,942, 4,977, 10,331, 33,767 and 82,019 monomials. At each size, the corresponding negative control uses uniformly chosen monomials within each degree, conditioned on exactly the same counts as the hidden fixture. Both families use one seed at each width.

## Measurements

- Cold seconds include creation of a fresh simulator or plan and querying the same selected basis-state probabilities. There are four to five probe values per fixture. The original plan takes the public ANF directly and its time includes discovery, rejected candidates, successful verification, and output extraction. Fixture generation, imports, startup, and oracle checks are outside the timed region.
- Warm seconds cover exactly 1,000 fresh samples from the already prepared representation. First use of the sampling path, preparation of a floating or integer CDF, and the requisite snapshot or vector conversions all count. The DDSIM warm route for n <= 26 expands the already built diagram before drawing samples. Its unused larger-width route would call native sampling end to end and is labeled as re-simulation.
- Every worker is pinned to one logical CPU. The main and follow-up batches may overlap on this shared host. Timings are single observations per successful run. RSS is the Linux process high-water mark when reported, otherwise a sampled lower bound on the peak for stopped runs. It includes Python and dependencies.
- Exponential state-vector methods use a 2,200 MiB process budget. At 30 qubits a single complex64 qsim vector would already be 8 GiB. A wide circuit with a guard status was not run to allocation. The cotengra path search uses a reusable, 12-trial greedy optimizer with a 2-second requested planner limit (cooperative) and a 384 MiB single tensor bound. No bond truncation or probabilistic approximation is used by the applicable external engines. Their draws still use floating-point probabilities.
- The main external setup/probability stage had a 32-second deadline and sampling a 45-second deadline. The MPS retry stage used a 90-second cold deadline. The original plan had 300 seconds for cold computation and 95 seconds for sampling. Deadlines cover execution after backend import. Warm deadlines reset when the cold output is emitted. See the raw rows for the failed stage and measured elapsed time.

## Baselines and checks

- Google qsim uses one thread, four-qubit gate fusion and complex64 evolution. A numerical CDF over the reusable state produces the warm draws.
- Aer MPS evolves the canonical Z/CZ/CCZ list (native H–CCX–H lowering for CCZ) with the truncation threshold set to zero, no explicit cap on bond dimension, and native conditional matrix-product-state sampling. The initial adapter requested Aer output probabilities from integer indices. Aer rejects indices above its native integer range. The corrected adapter exports the MPS snapshot and computes selected probabilities by multiplying the appropriate site matrices and bond vectors. That corrected adapter is used for the 75/100-qubit conclusions. Initial adapter failures are classified separately from simulator resource limits.
- MQT DDSIM retains its native decision diagram for probability queries. Its node tolerance is the package default and configured fidelity is one. The 20-qubit warm results include state expansion and CDF construction.
- Cotengra contracts the binary phase hypergraph using an optimized order. Scalar paths are reused across probes. The 20-qubit sampler contracts the phase tensor with open wires and Walsh-transforms it. The larger-width adapter uses conditional probabilities with shared unobserved indices between the two phase copies. None of the larger tensor runs reached warm sampling.
- The additional Walsh baseline uses integer Möbius and Walsh transforms on all 2^n entries, then samples with an integer cumulative mass. It has no discovery step. It is both a small exact comparator and an independent full-distribution check for the family's conditional oracle.

Checked probabilities are compared as exact rationals for the two integer methods. Numerical methods report max absolute error, max relative error on nonzero probabilities, and probability leakage on zero outputs. The tests use an independent complete signed Walsh transform at 20 qubits and the planted-coordinate reference at larger hidden sizes, using direct matrix inversions at controls of weights zero through two and an independent binary quadratic elimination. The oracle checks do not share the recognizer's candidate search. Large random controls have exact parity references via the gap of a quadratic derivative. Exact amplitude probes are unavailable on those wide random instances. Warm draws are checked against exact parity moments, and against output support exhaustively for the 20-qubit streams and on 128 draws per stream at larger hidden widths. These checks detect several classes of sampling errors. They do not measure total variation distance or establish exactness of a numerical sampler.

## Commands

The original source archive is included byte-for-byte with SHA-256
`578cd1163251bd61a9d14d3a18f84297021d101d61f5017ebf0d8e2525f37b50`.
Its original Library source is [iqp_algebra_research.zip](https://chatgpt.com/library?file_id=libfile_fde3_f-e63caf9588408191be1de55629c1098c_2ee6d50be8bc819199a0016a10fe3e91&account_id=personal).
In the archived benchmark the vendor file is in `sources/`. From the extracted root on Linux:

```sh
mkdir -p original
unzip -q sources/iqp_algebra_research.zip -d original
python3.12 -m venv .bench-env
. .bench-env/bin/activate
python -m pip install -r bench/requirements.txt
OPENBLAS_NUM_THREADS=1 python bench/fixtures.py
python bench/run.py --out original --methods ours --jobs 3
python bench/run.py --out baselines --methods qsim aer_mps tensor dd --jobs 3
python bench/run.py --out tensor_retry --methods tensor --cases hidden20 hidden30 hidden40 --jobs 1
IQP_BASE_SECONDS=90 python bench/run.py --out mps_retry --methods aer_mps --cases hidden20 hidden75 hidden100 random20 random75 random100 --jobs 3
python bench/run.py --out walsh --methods walsh --jobs 1
OPENBLAS_NUM_THREADS=1 python bench/accuracy.py
python bench/merge.py
```

These commands use the final fixed adapters throughout. The stored measurements retain successful original attempts and supersede adapter errors with corrected full runs. For clean timing comparisons, move existing result directories before launching a new campaign.

## Sources

- [Google qsim](https://github.com/quantumlib/qsim) and [memory guidance](https://quantumai.google/qsim/choose_hw)
- [Qiskit Aer simulation methods and options](https://qiskit.github.io/qiskit-aer/stubs/qiskit_aer.AerSimulator.html)
- [Cotengra documentation](https://cotengra.readthedocs.io/en/latest/)
- [Munich Quantum Toolkit DDSIM](https://github.com/munich-quantum-toolkit/ddsim)
- [Bläser et al., Verifiable quantum advantage based on polynomials with planted structures](https://arxiv.org/html/2609.39918v1). Their Theorem 37 announces an expected-time bound for one exact cubic amplitude. No public timing implementation was identified. Their Theorem 67 covers certificate recovery under a different randomized planting promise. Neither result supplies measured runtimes on these fixtures.

## Sensitivity and diagnostics

The two 20-qubit repeat batches run on exactly the same frozen inputs and preserve each timing. They omit Aer, which has separate extended budgets. A separate Aer 20-qubit sensitivity batch sets the documented numerical bond cutoff to 1e-16 and permits 65 seconds. It is excluded from the main zero-cutoff table. To reproduce:

```sh
python bench/run.py --out repeat20_a --methods ours qsim tensor dd walsh --cases hidden20 random20 --jobs 3
python bench/run.py --out repeat20_b --methods ours qsim tensor dd walsh --cases hidden20 random20 --jobs 3
IQP_AER_CUTOFF=1e-16 IQP_BASE_SECONDS=65 python bench/run.py --out mps_default_sensitivity --methods aer_mps --cases hidden20 random20 --jobs 2
timeout 140s python bench/profile_original.py hidden75
OPENBLAS_NUM_THREADS=1 python original/iqp_algebra/verification.py
```

The profiler dumps one Python stack every ten seconds. It is an untimed follow-up to locate preparation work at 75 qubits. It is useful for localization and does not give a complete allocation of stage times.
