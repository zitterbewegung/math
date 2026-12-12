# Scrambled IQP benchmark update — full matrix modules

The original coupled-GF(4) benchmark timed out during preparation at 75 and 100 qubits. The full matrix-module experiments below use a distinct constructed family with its own recognizer and generator. At 172 qubits, the new run completed discovery, verification and selected probabilities in 9.02 seconds, then drew 1,000 exact samples in 2.85 seconds. Both original archives are enclosed byte-for-byte.

## Why the matrix modules matter

For a hidden decomposition `V = C ⊕ W`, the path instances have eight-dimensional private modules `W_e`, each associated with two shared controls. On a module, the affine polar matrix is `B0 + c_i B1 + c_j B2`. The verified local example has all seven nonzero slices in the span of the three forms nonsingular. Its relative operators `B0^-1 B1` and `B0^-1 B2` generate the full 64-dimensional `Mat_8(F2)`. There is no nonzero proper invariant subspace under that algebra. A common Lagrangian would be invariant under both relative operators by self-adjointness with respect to the reference form, so none exists. The path family has zero cubic radical and minimum quadratic-restriction codimension linear in the number of qubits.

1. **Discover.** A private vector supported in one module gives a rank-four contraction. A vector with nonzero control activates an invertible private slice of rank at least eight. Thus the span of the rank-at-most-four directions is a canonical private space. Contraction-kernel consensus recovers a candidate via sums and intersections of sampled kernels.
2. **Certify.** Exact algebra verifies the rank gap and module decomposition. For the stated two-control, dimension-at-least-eight promise and fixed error probability, the analysis gives $O(n^3\log^3 n\log\log n)$ binary-field operations for randomized discovery. The deterministic certificate, packed basis transformation, and Fourier preparation have separate costs. The finite practical schedule used in the benchmark is verified on acceptance and has empirical coverage.
3. **Simulate.** The signed local quadratic Fourier transforms retain their Gauss signs and label shifts. After exact verification that the conditional control phase remains quadratic, the algorithm draws uniform private Fourier labels and samples the conditional quadratic control distribution exactly. The general cubic input still need not admit this reduction.

The earlier archived comparison held the matrix-module ANF fixed and measured both implementations on the same inputs. At 19 qubits preparation fell from 0.888 s to 0.0275 s (32.3×). At 28 it fell from 12.519 s to 0.0639 s (196×). The update combines consensus, a faster exact basis transformation and module splitting. Those speedups measure the complete preparation change.

## Fresh benchmark

See `module/RESULTS.md` and the raw records for the run. Each worker uses one logical CPU. Cold time includes discovery, verification, preparation and the selected probabilities. Warm time measures the actual batch of 1,000 draws. Input generation, imports and independent checks are outside the timer. The Intel Xeon Platinum 8573C runs each use one fixed fixture seed. Reported peak RSS includes dependencies and parsing. The four external baselines were retested at 19, 28 and 37 qubits and on the 19-qubit random control. Their cold deadline was 32 seconds, and the process budget was 2,200 MiB. Numerical external samplers use their own floating-point representations. The exact reference uses the dense Walsh transform through 19 qubits and independent local Walsh tables plus quadratic gap elimination on the larger structured instances. The support check verifies that each checked output has positive exact probability. It does not test the entire output law.

## Scope and prior art

Montanaro's Proposition 13 branches over a supplied hitting set to compute a gap. The matrix-module reduction uses verified local Fourier fibres with growing global restriction codimension. Bläser et al.'s Theorem 67 gives randomized recovery of an independent space on a different planted distribution with a supplied dimension parameter and bound $O(hn^3 2^{n-h})$. Neither theorem yields the matrix-module recovery-and-sampling guarantee under the promises tested here. The signed quadratic Fourier identity is established, and the scoped contributions are whole-space discovery under the module promise and certified composition across the recovered modules.

- [Montanaro, Proposition 13](https://arxiv.org/pdf/1607.08473)
- [Bläser et al., Theorem 67](https://arxiv.org/html/2609.39918v1)
- [Draisma and Shaw, Singular lines of trilinear forms](https://arxiv.org/abs/0909.5676)

## Reproduce

From the archive's root:

```sh
unzip -q vendor/iqp_geometry_research.zip -d vendor
python3.12 -m venv .env
. .env/bin/activate
python -m pip install -r module/requirements.txt
OPENBLAS_NUM_THREADS=1 python module/make_cases.py
python module/run.py --methods module --out module_runs --jobs 3
python module/run.py --methods qsim aer_mps tensor dd --out external --cases hidden19 hidden28 hidden37 random19 --jobs 3
python module/run.py --methods walsh --out exact_walsh --cases hidden19 random19 --jobs 1
OPENBLAS_NUM_THREADS=1 python module/check_draws.py
python module/render.py
```

The original timed comparison remains available inside `vendor/iqp_hidden_coordinate_benchmark.zip`. The source archive `vendor/iqp_geometry_research.zip` includes the mathematical report and the separately recorded older preparation comparisons.
